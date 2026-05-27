"""Parser: txt/pdf/docx/image bytes → normalized text + ParsedDoc metadata.

Day 2 scope (plan §1.4) + Day 7 OCR extension. Images are processed via
GigaChat Pro vision (``extract_text_from_image``); no local Tesseract.

Normalization rules:
  - decode as utf-8 with errors='replace' for txt (best-effort; tolerates
    Cyrillic with BOM, CP1251 misencoded files surface as � rather than crash)
  - strip NUL bytes (\\x00) — PDFs occasionally embed them and they break
    Postgres TEXT inserts
  - collapse runs of >2 blank lines into exactly 2 (preserve paragraph
    boundaries — analyzer relies on them — but kill noise)
  - rstrip each line (trailing whitespace adds zero signal)
  - no leading/trailing blank lines on the final string

We intentionally do NOT collapse intra-paragraph whitespace: a math
worksheet's "x  =  2" is meaningful spacing that analyzer prompts will
parse.
"""

from __future__ import annotations

import io
import os
import re

from pydantic import BaseModel, Field

# Module-level so the route layer can map back to TASK_SOURCE_TYPES on
# the tasks table without re-declaring the mapping.
SUPPORTED_MIME_TYPES: dict[str, str] = {
    "text/plain": "text",
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": "pptx",
    "image/jpeg": "img",
    "image/png": "img",
}


class UnsupportedMimeTypeError(ValueError):
    """Raised for mime types outside SUPPORTED_MIME_TYPES.

    The route layer catches this and returns 415 Unsupported Media Type.
    """


class ParserError(ValueError):
    """Raised when the file is structurally broken (corrupt PDF, empty docx, etc.).

    Distinct from UnsupportedMimeTypeError so the route layer can return
    422 (you sent the wrong content) vs 415 (we don't accept that type).
    """


class ParsedDoc(BaseModel):
    """Result of parsing a single uploaded file.

    `source_type` matches db.models.TASK_SOURCE_TYPES so it can be written
    straight into tasks.source_type without remapping.
    """

    text: str = Field(..., description="Normalized text, ready for analyzer.")
    source_type: str = Field(..., description="One of: text, pdf, docx, pptx, img.")
    char_count: int = Field(..., ge=0)
    page_count: int | None = Field(
        None, description="Page count for PDFs; None for txt/docx (no inherent paging)."
    )


_MULTI_BLANK_RE = re.compile(r"\n{3,}")
# pypdf reads KaTeX/PDF superscripts as separate "-2"/"−2" tokens (not ²).
_ORPHAN_FORMULA_LINE_RE = re.compile(
    r"^(?:[xX2].*=.+|D\s*=\s*.+)$"
)
_INCOMPLETE_TASK_RE = re.compile(
    r"^(\d+)\)\s*(.+уравнени[еяю]|.+дискриминант.+формуле)\s*$",
    re.IGNORECASE | re.DOTALL,
)
_NUMBERED_TASK = re.compile(r"^(\d+)[\.\)]\s+")
_VAR_ASSIGN_LINE = re.compile(
    r"^(?:[abxy]\s*=|P\s*=|S\s*=|\d+\s*x\s*[+\-]|\\dfrac|dfrac\()",
    re.IGNORECASE,
)


def _fix_super2_tokens(line: str) -> str:
    """Turn pypdf's spurious \"x -2 7x\" into \"x² − 7x\" (best-effort)."""
    s = line.strip()
    if not s or ("2" not in s and "²" not in s):
        return line
    s = re.sub(
        r"\bx\s*[−\-]\s*2\s+(\d+)\s*x\s*\+\s*(\d+)\s*=\s*0",
        r"x² − \1x + \2 = 0",
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(
        r"\b2x\s*[−\-]\s*2\s+(\d+)\s*x\s*\+\s*(\d+)\s*=\s*0",
        r"2x² − \1x + \2 = 0",
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(
        r"\bD\s*=\s*b\s*[−\-]\s*2\s+4ac",
        "D = b² − 4ac",
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(r"\s*([=+−\-])\s*", r" \1 ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _is_orphan_formula_line(line: str) -> bool:
    fixed = _fix_super2_tokens(line)
    return bool(_ORPHAN_FORMULA_LINE_RE.match(fixed))


def _pdf_text_needs_formula_repair(text: str) -> bool:
    """Detect pypdf+KaTeX PDF layout: orphan formulas and/or split task lines."""
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if _is_orphan_formula_line(stripped):
            return True
        if _INCOMPLETE_TASK_RE.match(stripped):
            return True
    return False


def _repair_katex_pdf_text(text: str) -> str:
    """Repair common pypdf extraction failures from KaTeX-rendered math PDFs."""
    lines = [ln for ln in text.splitlines()]
    if not lines:
        return text

    footer_idx: int | None = None
    for i, line in enumerate(lines):
        if "TeacherFlow" in line and "KaTeX" in line:
            footer_idx = i
            break

    body_end = footer_idx if footer_idx is not None else len(lines)
    body_lines = lines[:body_end]
    tail_start = (footer_idx + 1) if footer_idx is not None else len(lines)

    formulas: list[str] = []
    for line in lines[tail_start:]:
        stripped = line.strip()
        if not stripped:
            continue
        if _is_orphan_formula_line(stripped):
            formulas.append(_fix_super2_tokens(stripped))

    # Without a meta footer, pypdf often leaves formulas at the end of the body.
    while body_lines:
        stripped = body_lines[-1].strip()
        if not stripped:
            body_lines.pop()
            continue
        if _is_orphan_formula_line(stripped):
            formulas.insert(0, _fix_super2_tokens(stripped))
            body_lines.pop()
            continue
        break

    merged: list[str] = []
    formula_idx = 0
    i = 0
    while i < len(body_lines):
        line = body_lines[i]
        stripped = line.strip()
        task_match = _INCOMPLETE_TASK_RE.match(stripped) if stripped else None
        next_line = body_lines[i + 1].strip() if i + 1 < len(body_lines) else ""
        next_starts_dot = next_line.startswith(".") or next_line in {".", "。"}

        # Task 1: "Решите уравнение" then ". Запишите оба корня." (pypdf merges dot with tail)
        if (
            task_match
            and "уравнен" in task_match.group(2).lower()
            and next_starts_dot
            and formula_idx < len(formulas)
        ):
            num, prefix = task_match.groups()
            formula = formulas[formula_idx]
            formula_idx += 1
            dot_tail = next_line.lstrip(". ").strip()
            merged.append(f"{num}) {prefix.strip()} {formula}. {dot_tail}")
            i += 2
            continue

        # Task 2: "Для уравнения" / "вычислите дискриминант по формуле" / tail (two formulas)
        if (
            task_match
            and "для уравнения" in task_match.group(2).lower()
            and formula_idx + 1 <= len(formulas)
            and i + 2 < len(body_lines)
            and "дискриминант" in next_line.lower()
        ):
            num = task_match.group(1)
            eq_formula = formulas[formula_idx]
            formula_idx += 1
            d_formula = formulas[formula_idx]
            formula_idx += 1
            rest = body_lines[i + 2].strip()
            merged.append(
                f"{num}) Для уравнения {eq_formula} {next_line} {d_formula} {rest}"
            )
            i += 3
            continue

        if stripped in {".", "。"}:
            i += 1
            continue
        merged.append(line)
        i += 1

    if footer_idx is not None:
        merged.append(lines[footer_idx])
    for formula in formulas[formula_idx:]:
        merged.append(formula)
    return "\n".join(merged)


def _split_vars_pdf_needs_repair(text: str) -> bool:
    """Rectangle/algebra PDFs where pypdf drops $a=12$ onto tail lines."""
    if not re.search(r"^1\).*(?:прямоугольник|сторонами\s+см)", text, re.I | re.M):
        return False
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    numbered = [ln for ln in lines if _NUMBERED_TASK.match(ln)]
    if len(numbered) < 2:
        return False
    if any(re.search(r"a\s*=\s*\d+", ln, re.I) for ln in numbered):
        return False
    return any(_VAR_ASSIGN_LINE.match(ln) for ln in lines)


def _repair_split_pdf_variables(text: str) -> str:
    """Re-attach variable/formula lines pypdf leaves after numbered tasks (algebra PDFs)."""
    lines = [ln.rstrip() for ln in text.splitlines()]
    task_idxs = [
        i
        for i, ln in enumerate(lines)
        if ln.strip() and _NUMBERED_TASK.match(ln.strip())
    ]
    if len(task_idxs) < 2:
        return text

    tail: list[str] = []
    cut = len(lines)
    for i in range(len(lines) - 1, task_idxs[-1], -1):
        stripped = lines[i].strip()
        if not stripped:
            cut = i
            continue
        if "TeacherFlow" in stripped or "KaTeX" in stripped:
            cut = i
            continue
        if _VAR_ASSIGN_LINE.match(stripped) or stripped in {"2", "3x+5"}:
            tail.insert(0, stripped)
            cut = i
            continue
        break

    if not tail:
        return text

    body = lines[:cut]
    footer = lines[cut:]

    def _inject(task_idx: int, extra: str) -> None:
        if task_idx >= len(body):
            return
        line = body[task_idx].rstrip()
        if extra.lower() not in line.lower():
            body[task_idx] = f"{line} {extra}".strip()

    rect_vars: list[str] = []
    expr_vars: list[str] = []
    for piece in tail:
        low = piece.lower()
        if low.startswith(("a=", "b=", "p=", "s=")):
            rect_vars.append(piece)
        else:
            expr_vars.append(piece)

    if task_idxs and rect_vars:
        _inject(task_idxs[0], " ".join(rect_vars))
    if len(task_idxs) > 1 and expr_vars:
        _inject(task_idxs[1], " ".join(expr_vars))

    return "\n".join(body + footer)


def _normalize(raw: str) -> str:
    # NUL bytes break Postgres TEXT — strip before anything else.
    cleaned = raw.replace("\x00", "")
    # rstrip every line, then collapse 3+ blank lines down to 2.
    lines = [line.rstrip() for line in cleaned.splitlines()]
    joined = "\n".join(lines)
    joined = _MULTI_BLANK_RE.sub("\n\n", joined)
    return joined.strip()


def _parse_txt(data: bytes) -> tuple[str, int | None]:
    # errors='replace' rather than 'strict': a worksheet with one stray
    # byte shouldn't 500 the upload. The analyzer can still work around �.
    return data.decode("utf-8", errors="replace"), None


def _parse_pdf(data: bytes) -> tuple[str, int | None]:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(io.BytesIO(data))
    except (PdfReadError, OSError) as exc:
        raise ParserError(f"corrupt PDF: {exc}") from exc

    pages = reader.pages
    # extract_text() can return None for image-only pages; treat as empty.
    text = "\n\n".join((p.extract_text() or "") for p in pages)
    if _pdf_text_needs_formula_repair(text):
        text = _repair_katex_pdf_text(text)
    if _split_vars_pdf_needs_repair(text):
        text = _repair_split_pdf_variables(text)
    return text, len(pages)


def _parse_pptx(data: bytes) -> tuple[str, int | None]:
    import zipfile

    from pptx import Presentation
    from pptx.exc import PackageNotFoundError

    try:
        prs = Presentation(io.BytesIO(data))
    except (PackageNotFoundError, zipfile.BadZipFile, OSError, ValueError) as exc:
        raise ParserError(f"corrupt PPTX: {exc}") from exc

    chunks: list[str] = []
    for slide in prs.slides:
        for shape in slide.shapes:
            text = getattr(shape, "text", None)
            if text and text.strip():
                chunks.append(text.strip())
    return "\n\n".join(chunks), len(prs.slides)


def _parse_docx(data: bytes) -> tuple[str, int | None]:
    # python-docx surfaces multiple exception types on corrupt input:
    # PackageNotFoundError for missing/malformed OPC package, BadZipFile
    # from the stdlib zipfile module when the bytes aren't even a zip.
    # Catch all of them so callers see a single ParserError.
    import zipfile

    from docx import Document
    from docx.opc.exceptions import PackageNotFoundError

    try:
        doc = Document(io.BytesIO(data))
    except (PackageNotFoundError, zipfile.BadZipFile, OSError, ValueError) as exc:
        raise ParserError(f"corrupt DOCX: {exc}") from exc

    # Paragraphs only — tables and headers are out of Day 2 scope. A math
    # worksheet that puts problems in a table will surface as empty text
    # and the analyzer will reject it; that's acceptable for the hackathon
    # demo (we control the input format).
    text = "\n\n".join(p.text for p in doc.paragraphs)
    return text, None


def _ensure_readable_image(data: bytes) -> None:
    """Reject corrupt uploads before spending an OCR LLM call."""
    from PIL import Image

    try:
        with Image.open(io.BytesIO(data)) as img:
            img.verify()
    except Exception as exc:
        raise ParserError(f"corrupt image: {exc}") from exc


def _parse_image(data: bytes, mime_type: str) -> tuple[str, int | None]:
    _ensure_readable_image(data)
    return _parse_image_gigachat(data, mime_type), None


def _parse_png(data: bytes) -> tuple[str, int | None]:
    return _parse_image(data, "image/png")


def _parse_jpeg(data: bytes) -> tuple[str, int | None]:
    return _parse_image(data, "image/jpeg")


def _parse_image_gigachat(data: bytes, mime_type: str) -> str:
    from apps.api.llm.base import LLMError
    from apps.api.llm.gigachat_client import GigaChatClient

    from apps.api.exports.text_format import normalize_worksheet_line_breaks

    from apps.api.exports.math_delimiters import normalize_caret_math_delimiters

    try:
        client = GigaChatClient(model=os.environ.get("GIGACHAT_MODEL_OCR", "GigaChat-2-Pro"))
        raw = client.extract_text_from_image(data=data, mime_type=mime_type)
        normalized = normalize_worksheet_line_breaks(raw).strip()
        return normalize_caret_math_delimiters(normalized)
    except LLMError as exc:
        raise ParserError(f"GigaChat OCR failed: {exc}") from exc


_DISPATCH = {
    "text/plain": _parse_txt,
    "application/pdf": _parse_pdf,
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": _parse_docx,
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": _parse_pptx,
    "image/jpeg": _parse_jpeg,
    "image/png": _parse_png,
}


def parse(data: bytes, mime_type: str) -> ParsedDoc:
    """Parse bytes of a known mime type into ParsedDoc.

    Raises:
        UnsupportedMimeTypeError: mime_type not in SUPPORTED_MIME_TYPES.
        ParserError: file is structurally broken.
    """
    if mime_type not in _DISPATCH:
        raise UnsupportedMimeTypeError(
            f"unsupported mime type: {mime_type!r}; "
            f"supported: {sorted(SUPPORTED_MIME_TYPES)}"
        )

    raw_text, page_count = _DISPATCH[mime_type](data)
    text = _normalize(raw_text)
    return ParsedDoc(
        text=text,
        source_type=SUPPORTED_MIME_TYPES[mime_type],
        char_count=len(text),
        page_count=page_count,
    )
