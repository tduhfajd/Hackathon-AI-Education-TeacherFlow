"""Parser: txt/pdf/docx/image bytes → normalized text + ParsedDoc metadata.

Day 2 scope (plan §1.4) + Day 7 OCR extension. Images are processed via
Tesseract (pytesseract) with rus+eng language pack for Cyrillic math
worksheets and English exercises.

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
import re

from pydantic import BaseModel, Field

# Module-level so the route layer can map back to TASK_SOURCE_TYPES on
# the tasks table without re-declaring the mapping.
SUPPORTED_MIME_TYPES: dict[str, str] = {
    "text/plain": "text",
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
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
    source_type: str = Field(..., description="One of: text, pdf, docx, img.")
    char_count: int = Field(..., ge=0)
    page_count: int | None = Field(
        None, description="Page count for PDFs; None for txt/docx (no inherent paging)."
    )


_MULTI_BLANK_RE = re.compile(r"\n{3,}")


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
    return text, len(pages)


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


def _parse_image(data: bytes) -> tuple[str, int | None]:
    import pytesseract
    from PIL import Image

    try:
        img = Image.open(io.BytesIO(data))
    except Exception as exc:
        raise ParserError(f"corrupt image: {exc}") from exc

    # rus+eng covers Cyrillic math worksheets and English exercises.
    try:
        text = pytesseract.image_to_string(img, lang="rus+eng")
    except pytesseract.TesseractNotFoundError as exc:
        raise ParserError("OCR failed: tesseract binary is not installed") from exc
    except pytesseract.TesseractError as exc:
        raise ParserError(f"OCR failed: {exc}") from exc

    return text, None


_DISPATCH = {
    "text/plain": _parse_txt,
    "application/pdf": _parse_pdf,
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": _parse_docx,
    "image/jpeg": _parse_image,
    "image/png": _parse_image,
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
