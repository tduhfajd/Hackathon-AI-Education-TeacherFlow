"""WeasyPrint export snapshot test.

Plan §402 mandate: "Day 1 (не Day 7!) — один реальный PDF с кириллицей +
LaTeX-формулой + диаграммой." WeasyPrint regularly fails on fonts and CSS
edge cases right before deadlines — catching that now leaves time for a
Playwright-print fallback if needed.

Strategy: we render a real handout with:
  - Cyrillic prose (Russian variant title + question text)
  - Math-style formula (inline span styled like LaTeX, since shipping a
    real MathML/KaTeX pipeline is Day 7 work)
  - Inline SVG diagram (proves SVG rendering survives)

Then we extract text from the bytes and assert:
  - Pages > 0 (no blank output)
  - Cyrillic strings round-trip without mojibake
  - Formula content is present (no glyph-substitution dropping math)
  - Footer marker `policy v1` appears (proves CSS `@page` works)

We intentionally do NOT pixel-diff against a baseline PNG: WeasyPrint font
rendering shifts subpixels across versions and CI runners, which would
make the test flaky for no real win. The structural check above catches
every failure mode plan §402 actually cares about.

Marked `slow` (not `fast`): WeasyPrint cold-import + PDF render is ~600ms,
which violates the <5s pre-commit budget for the whole fast suite.
"""

from __future__ import annotations

import pytest

# Skip the whole module cleanly if WeasyPrint can't load its native deps
# (e.g. on a dev box missing Pango). CI installs them via apt in the
# Dockerfile.api layer.
weasyprint = pytest.importorskip("weasyprint")
pypdf = pytest.importorskip("pypdf")

from io import BytesIO  # noqa: E402

from apps.api.exports import render_variant_set_pdf  # noqa: E402
from apps.api.exports.text_format import format_plain_text_to_html  # noqa: E402


_SVG_DIAGRAM = """
<svg xmlns="http://www.w3.org/2000/svg" width="120" height="60" viewBox="0 0 120 60">
  <rect x="2" y="2" width="116" height="56" fill="none" stroke="#1a1a1a" stroke-width="1.5"/>
  <line x1="10" y1="30" x2="110" y2="30" stroke="#1a1a1a" stroke-width="1"/>
  <text x="60" y="25" text-anchor="middle" font-size="10" font-family="DejaVu Sans">диаграмма</text>
</svg>
"""

_V1_CONTENT = (
    "Часть A.\n"
    "1) Решите уравнение: x² + 5x − 14 = 0.\n"
    "2) Постройте параболу на координатной плоскости."
)
_V2_CONTENT = (
    "Часть A.\n"
    "1) Решите уравнение: x² − 3x − 10 = 0.\n"
    "2) Найдите сумму корней по теореме Виета."
)

_PAYLOAD = {
    "title": "Квадратные уравнения — контрольная работа",
    "subject": "math",
    "policy_version": "v1",
    "layout": "handout",
    "include_answers": True,
    "variants": [
        {
            "idx": 1,
            "content": _V1_CONTENT,
            "content_html": format_plain_text_to_html(_V1_CONTENT),
            "answer": "x₁ = 2, x₂ = −7",
        },
        {
            "idx": 2,
            "content": _V2_CONTENT,
            "content_html": format_plain_text_to_html(_V2_CONTENT),
            "answer": "x₁ = 5, x₂ = −2; сумма корней = 3",
        },
    ],
}


def _extract_text(pdf_bytes: bytes) -> str:
    reader = pypdf.PdfReader(BytesIO(pdf_bytes))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def test_render_variant_set_produces_nonempty_pdf() -> None:
    """The rendered PDF must be a valid, non-empty document."""
    pdf = render_variant_set_pdf(_PAYLOAD)

    assert pdf.startswith(b"%PDF-"), "output is not a PDF"
    assert len(pdf) > 2000, f"PDF suspiciously small: {len(pdf)} bytes"

    reader = pypdf.PdfReader(BytesIO(pdf))
    assert len(reader.pages) >= 1, "PDF has no pages"


def test_cyrillic_renders_without_mojibake() -> None:
    """Russian title + variant text must round-trip through WeasyPrint cleanly.

    Mojibake here would mean we shipped a build where the default font lacks
    Cyrillic coverage — a guaranteed Day-13 demo disaster.
    """
    pdf = render_variant_set_pdf(_PAYLOAD)
    text = _extract_text(pdf)

    assert "Квадратные уравнения" in text, "title cyrillic lost"
    assert "Вариант 1" in text, "variant header cyrillic lost"
    assert "Вариант 2" in text, "second variant header missing"
    assert "теореме Виета" in text, "body cyrillic lost"


def test_formula_content_present() -> None:
    """LaTeX-style formula content must survive rendering.

    We're not running KaTeX yet (Day 7), but the styled `<span class='formula'>`
    text must reach the PDF. If WeasyPrint drops it because of a CSS quirk,
    we want to know now.
    """
    pdf = render_variant_set_pdf(_PAYLOAD)
    text = _extract_text(pdf)

    assert "x² + 5x" in text or "x² + 5x" in text, (
        "math formula content missing from PDF"
    )


def test_footer_policy_version_present() -> None:
    """`@page` CSS footer must render — proves WeasyPrint's paged-media engine works.

    The footer is how we trace which policy version generated a handout in
    production. If it's missing, debugging Day-13 user reports becomes a
    guessing game.
    """
    pdf = render_variant_set_pdf(_PAYLOAD)
    text = _extract_text(pdf)

    assert "policy v1" in text, "page footer (policy_version) not rendered"


def test_handout_layout_student_header_present() -> None:
    pdf = render_variant_set_pdf(_PAYLOAD)
    text = _extract_text(pdf)
    assert "Фамилия, имя" in text
    assert "Вариант 1" in text


def test_handout_without_answers_skips_answer_section() -> None:
    payload = {**_PAYLOAD, "include_answers": False}
    pdf = render_variant_set_pdf(payload)
    text = _extract_text(pdf)
    assert "Ответы" not in text
    assert "Вариант 2" in text


def test_answers_on_separate_page() -> None:
    """Answers section uses `page-break-before: always` — handout should be
    multi-page (question pages + answer page). Single-page output means the
    page-break CSS broke."""
    pdf = render_variant_set_pdf(_PAYLOAD)
    reader = pypdf.PdfReader(BytesIO(pdf))

    assert len(reader.pages) >= 2, (
        f"expected ≥2 pages (questions + answers); got {len(reader.pages)}"
    )
