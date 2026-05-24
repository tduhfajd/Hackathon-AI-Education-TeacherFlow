"""PDF export module — Day 7 builds the real route; PR #8 lays the foundation.

Plan §402: snapshot-test WeasyPrint on Day 1 (not Day 7) — cyrillic + LaTeX-style
formula + diagram. WeasyPrint regularly breaks on fonts/CSS edge cases close to
deadline; catching that on Day 1 leaves time for a Playwright-print fallback.

This module is intentionally minimal:
  - `render_variant_set_pdf(...)`: dict in, bytes out
  - Jinja2 template at templates/variant_set.html
  - No DB access, no FastAPI route — those land on Day 7

The Day 7 route (`/api/exports/{variant_set_id}/pdf`) will load the
VariantSet from DB, shape it into the dict this module expects, and stream
the bytes back.
"""

from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from apps.api.exports.math_render import katex_static_dir

_TEMPLATES_DIR = Path(__file__).parent / "templates"

_env = Environment(
    loader=FileSystemLoader(_TEMPLATES_DIR),
    autoescape=select_autoescape(["html", "xml"]),
)


def render_assignment_pdf(payload: dict) -> bytes:
    """Render assignment handouts or answer-key PDF (payload from assignment_payload.py)."""
    from weasyprint import HTML

    template = _env.get_template("assignment_export.html")
    katex_dir = katex_static_dir()
    html = template.render(**payload, katex_stylesheet=katex_dir is not None)
    if katex_dir:
        return HTML(string=html, base_url=str(katex_dir) + "/").write_pdf()
    return HTML(string=html).write_pdf()


def render_variant_set_pdf(payload: dict) -> bytes:
    """Render a variant-set handout to PDF bytes.

    Payload shape (mirrors what the Day 7 route will pass):
        {
          "title": str,           # task title shown in header
          "subject": str,         # "math" | "english" — shown as subject tag
          "policy_version": str,  # for footer traceability
          "variants": [
            {
              "idx": int,         # 1-based human-facing index
              "content": str,     # question text (may contain inline HTML formula)
              "answer": str,      # solution (printed on separate page or footer)
            },
            ...
          ],
        }
    """
    from weasyprint import HTML

    template = _env.get_template("variant_set.html")
    katex_dir = katex_static_dir()
    html = template.render(**payload, katex_stylesheet=katex_dir is not None)
    if katex_dir:
        return HTML(string=html, base_url=str(katex_dir) + "/").write_pdf()
    return HTML(string=html).write_pdf()


from apps.api.exports.docx import render_variant_set_docx  # noqa: E402
from apps.api.exports.zip_export import render_variant_set_zip  # noqa: E402

__all__ = [
    "render_assignment_pdf",
    "render_variant_set_pdf",
    "render_variant_set_docx",
    "render_variant_set_zip",
]
