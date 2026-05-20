"""DOCX export — variant-set handout as Word document.

Day 8. Mirrors the PDF payload shape from ``render_variant_set_pdf`` so the
export route can share the same DB → dict shaping logic.
"""

from __future__ import annotations

from io import BytesIO

from docx import Document
from docx.shared import Pt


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

    for variant in payload["variants"]:
        doc.add_heading(f"Вариант {variant['idx']}", level=1)
        doc.add_paragraph(variant["content"])

    doc.add_page_break()
    doc.add_heading("Ответы", level=1)
    for variant in payload["variants"]:
        answer = variant.get("answer") or "—"
        doc.add_paragraph(f"Вариант {variant['idx']}: {answer}")

    doc.add_paragraph(
        f"TeacherFlow · policy {payload.get('policy_version', '')}"
    ).runs[0].font.size = Pt(9)

    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()
