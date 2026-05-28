"""DOCX export — variant-set handout as Word document.

Day 8. Mirrors the PDF payload shape from ``render_variant_set_pdf`` so the
export route can share the same DB → dict shaping logic.
"""

from __future__ import annotations

from io import BytesIO
import re

from docx import Document
from docx.shared import Pt


_VULGAR_FRACTIONS = {
    "1/2": "½",
    "1/3": "⅓",
    "2/3": "⅔",
    "1/4": "¼",
    "3/4": "¾",
    "1/5": "⅕",
    "2/5": "⅖",
    "3/5": "⅗",
    "4/5": "⅘",
    "1/6": "⅙",
    "5/6": "⅚",
    "1/8": "⅛",
    "3/8": "⅜",
    "5/8": "⅝",
    "7/8": "⅞",
}


def _compact_common_mixed_fractions(text: str) -> str:
    """Turn ``1 1/3`` into ``1⅓`` for better Word readability."""
    out = text
    for frac, glyph in _VULGAR_FRACTIONS.items():
        out = re.sub(rf"\b(\d+)\s+{re.escape(frac)}\b", rf"\1{glyph}", out)
    return out


def render_variant_set_docx(payload: dict) -> bytes:
    """Render a variant-set handout to DOCX bytes.

    Payload shape matches ``render_variant_set_pdf`` (see exports/__init__.py).
    """
    doc = Document()
    title = doc.add_heading(payload["title"], level=0)
    title.runs[0].font.size = Pt(16)

    subject = payload.get("subject", "")
    if subject:
        doc.add_paragraph(f"Предмет: {subject}")

    layout = payload.get("layout", "handout")
    for i, variant in enumerate(payload["variants"]):
        if layout == "handout" and i > 0:
            doc.add_page_break()
        if layout == "handout":
            doc.add_paragraph(
                "Фамилия, имя: _________________________   "
                "Класс: _________   Дата: __________"
            )
        if payload.get("show_variant_number", True):
            header = f"Вариант {variant['idx']}"
            diff_label = variant.get("difficulty_label")
            if diff_label:
                header = f"{header} ({diff_label})"
            doc.add_heading(header, level=1)
        elif layout == "handout":
            doc.add_heading("Задания", level=1)
        from apps.api.exports.math_delimiters import simplify_fractions_for_print
        from apps.api.exports.text_format import normalize_worksheet_line_breaks

        content = normalize_worksheet_line_breaks(variant["content"])
        content = simplify_fractions_for_print(content)
        content = _compact_common_mixed_fractions(content)
        # Word doesn't render $...$ math delimiters; keep content readable.
        content = content.replace("$$", "").replace("$", "")

        for line in content.splitlines():
            stripped = line.strip()
            if stripped:
                doc.add_paragraph(stripped)

    if payload.get("include_answers", True):
        doc.add_page_break()
        doc.add_heading("Ответы (для учителя)", level=1)
        for variant in payload["variants"]:
            answer = variant.get("answer") or "—"
            doc.add_paragraph(f"Вариант {variant['idx']}: {answer}")

    doc.add_paragraph(
        f"TeacherFlow · policy {payload.get('policy_version', '')}"
    ).runs[0].font.size = Pt(9)

    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()
