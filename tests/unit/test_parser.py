"""Parser tests — txt/pdf/docx/image → ParsedDoc.

All fast (no network, no DB). Fixtures generated in-test rather than
committed as binary blobs:
  - keeps the repo grep-able
  - guarantees fixtures match the library versions we actually run
  - lets us assert on inputs we ourselves wrote (no surprise content)

PDFs are generated via pypdf since it's already a dependency (the
"write" side of the library is rarely used but reliable for tiny synthetic
docs). DOCX via python-docx. Image OCR via pytesseract (mocked in tests).
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import pytest
from docx import Document
from pypdf import PdfWriter

from apps.api.pipeline.parser import (
    ParsedDoc,
    ParserError,
    UnsupportedMimeTypeError,
    parse,
)

DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def _make_docx(paragraphs: list[str]) -> bytes:
    doc = Document()
    for p in paragraphs:
        doc.add_paragraph(p)
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _make_blank_pdf(n_pages: int) -> bytes:
    """Build an N-page PDF with blank pages.

    pypdf's text extraction returns None/empty for these — fine for testing
    page_count and the corrupt-PDF branch, not for testing text content.
    For text-content tests we use a hand-rolled minimal PDF below.
    """
    writer = PdfWriter()
    for _ in range(n_pages):
        writer.add_blank_page(width=595, height=842)  # A4
    buf = BytesIO()
    writer.write(buf)
    return buf.getvalue()


# A hand-rolled single-page PDF with one extractable text run.
# Built once via reportlab in a scratch session; checked-in here as a
# bytes literal so we don't pull reportlab into deps just for tests.
_PDF_WITH_TEXT = (
    b"%PDF-1.4\n"
    b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
    b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
    b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]"
    b"/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj\n"
    b"4 0 obj<</Length 44>>stream\n"
    b"BT /F1 24 Tf 100 700 Td (Hello World) Tj ET\n"
    b"endstream endobj\n"
    b"5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj\n"
    b"xref\n0 6\n"
    b"0000000000 65535 f\n"
    b"0000000009 00000 n\n"
    b"0000000052 00000 n\n"
    b"0000000098 00000 n\n"
    b"0000000183 00000 n\n"
    b"0000000273 00000 n\n"
    b"trailer<</Size 6/Root 1 0 R>>\n"
    b"startxref\n330\n%%EOF\n"
)


# --- mime dispatch --------------------------------------------------------

@pytest.mark.fast
def test_unsupported_mime_raises() -> None:
    with pytest.raises(UnsupportedMimeTypeError):
        parse(b"some random bytes", "application/octet-stream")


@pytest.mark.fast
def test_unsupported_mime_message_lists_supported() -> None:
    """Error message must guide the user to a valid type."""
    with pytest.raises(UnsupportedMimeTypeError, match="text/plain"):
        parse(b"x", "application/octet-stream")


# --- txt ------------------------------------------------------------------

@pytest.mark.fast
def test_parse_txt_basic() -> None:
    doc = parse(b"Reshite uravnenie: x + 5 = 12", "text/plain")
    assert isinstance(doc, ParsedDoc)
    assert doc.source_type == "text"
    assert doc.text == "Reshite uravnenie: x + 5 = 12"
    assert doc.char_count == 29
    assert doc.page_count is None


@pytest.mark.fast
def test_parse_txt_strips_nul_bytes() -> None:
    """NUL bytes break Postgres TEXT; must be stripped silently."""
    doc = parse(b"a\x00b\x00c", "text/plain")
    assert doc.text == "abc"


@pytest.mark.fast
def test_parse_txt_collapses_blank_lines() -> None:
    """3+ blank lines → exactly 2 (preserve paragraph boundaries, kill noise)."""
    raw = b"para one\n\n\n\n\npara two\n\n\n\npara three"
    doc = parse(raw, "text/plain")
    assert doc.text == "para one\n\npara two\n\npara three"


@pytest.mark.fast
def test_parse_txt_preserves_intra_paragraph_spacing() -> None:
    """Math worksheets use whitespace meaningfully — don't squash it."""
    doc = parse(b"x  =  2", "text/plain")
    assert doc.text == "x  =  2"


@pytest.mark.fast
def test_parse_txt_rstrips_lines() -> None:
    doc = parse(b"line one   \nline two\t\t", "text/plain")
    assert doc.text == "line one\nline two"


@pytest.mark.fast
def test_parse_txt_handles_cyrillic_utf8() -> None:
    doc = parse("Реши: x + 5 = 12".encode("utf-8"), "text/plain")
    assert "Реши" in doc.text


@pytest.mark.fast
def test_parse_txt_invalid_utf8_replaces_not_raises() -> None:
    """A stray byte in a worksheet shouldn't 500 the upload."""
    doc = parse(b"good\xffbad", "text/plain")
    assert "good" in doc.text
    assert "bad" in doc.text


@pytest.mark.fast
def test_parse_txt_empty_input() -> None:
    doc = parse(b"", "text/plain")
    assert doc.text == ""
    assert doc.char_count == 0


# --- pdf ------------------------------------------------------------------

@pytest.mark.fast
def test_parse_pdf_extracts_text_and_page_count() -> None:
    doc = parse(_PDF_WITH_TEXT, "application/pdf")
    assert doc.source_type == "pdf"
    assert doc.page_count == 1
    assert "Hello World" in doc.text


@pytest.mark.fast
def test_parse_pdf_multipage_blank_counts_pages() -> None:
    """Blank pages should still count — image-only PDFs are a valid input."""
    data = _make_blank_pdf(3)
    doc = parse(data, "application/pdf")
    assert doc.source_type == "pdf"
    assert doc.page_count == 3


@pytest.mark.fast
def test_parse_pdf_corrupt_raises_parser_error() -> None:
    with pytest.raises(ParserError, match="corrupt PDF"):
        parse(b"not a pdf at all", "application/pdf")


_KATEX_TEST_PDF = (
    Path(__file__).resolve().parents[2]
    / "docs"
    / "test-artifacts"
    / "math"
    / "math_01_katex_algebra.pdf"
)


@pytest.mark.fast
def test_parse_pdf_repairs_katex_test_artifact() -> None:
    """pypdf pulls KaTeX-rendered math to page tail; repair merges into tasks."""
    if not _KATEX_TEST_PDF.is_file():
        pytest.skip("test artifact PDF not generated yet")
    doc = parse(_KATEX_TEST_PDF.read_bytes(), "application/pdf")
    assert "1) Решите уравнение x² − 7x + 12 = 0. Запишите оба корня." in doc.text
    assert (
        "2) Для уравнения 2x² − 3x + 1 = 0 вычислите дискриминант по формуле "
        "D = b² − 4ac и укажите, сколько корней имеет уравнение."
    ) in doc.text
    assert "x −2 7x+12=0" not in doc.text


# --- docx -----------------------------------------------------------------

@pytest.mark.fast
def test_parse_docx_extracts_paragraphs() -> None:
    data = _make_docx(["First paragraph.", "Second paragraph."])
    doc = parse(data, DOCX_MIME)
    assert doc.source_type == "docx"
    assert doc.page_count is None
    assert doc.text == "First paragraph.\n\nSecond paragraph."


@pytest.mark.fast
def test_parse_docx_cyrillic() -> None:
    data = _make_docx(["Реши уравнение", "x + 5 = 12"])
    doc = parse(data, DOCX_MIME)
    assert "Реши уравнение" in doc.text
    assert "x + 5 = 12" in doc.text


@pytest.mark.fast
def test_parse_docx_corrupt_raises_parser_error() -> None:
    with pytest.raises(ParserError, match="corrupt DOCX"):
        parse(b"not a docx", DOCX_MIME)


@pytest.mark.fast
def test_parse_docx_empty_doc_returns_empty_text() -> None:
    """A docx with zero paragraphs is structurally valid — return empty text,
    don't raise. The route layer can reject empty payloads if it wants."""
    data = _make_docx([])
    doc = parse(data, DOCX_MIME)
    assert doc.text == ""


# --- image (OCR via pytesseract) ------------------------------------------

def _make_png_bytes() -> bytes:
    """Create a minimal valid 1x1 white PNG."""
    from PIL import Image

    img = Image.new("RGB", (10, 10), color="white")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_jpeg_bytes() -> bytes:
    from PIL import Image

    img = Image.new("RGB", (10, 10), color="white")
    buf = BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


@pytest.mark.fast
def test_parse_image_png_calls_tesseract() -> None:
    """PNG image → parse dispatches to _parse_image and calls pytesseract."""
    data = _make_png_bytes()
    with patch("pytesseract.image_to_string", return_value="Решите уравнение: x + 5 = 12") as mock_fn:
        doc = parse(data, "image/png")

    assert doc.source_type == "img"
    assert doc.page_count is None
    assert "Решите уравнение" in doc.text
    mock_fn.assert_called_once()
    _, kwargs = mock_fn.call_args
    assert kwargs["lang"] == "rus+eng"


@pytest.mark.fast
def test_parse_image_jpeg() -> None:
    data = _make_jpeg_bytes()
    with patch("pytesseract.image_to_string", return_value="Find 3/4 of 60"):
        doc = parse(data, "image/jpeg")

    assert doc.source_type == "img"
    assert "Find 3/4 of 60" in doc.text


@pytest.mark.fast
def test_parse_image_corrupt_raises_parser_error() -> None:
    with pytest.raises(ParserError, match="corrupt image"):
        parse(b"not an image at all", "image/jpeg")


@pytest.mark.fast
def test_parse_image_tesseract_error_raises_parser_error() -> None:
    data = _make_png_bytes()
    import pytesseract
    with patch(
        "pytesseract.image_to_string",
        side_effect=pytesseract.TesseractError("tesseract", 1),
    ):
        with pytest.raises(ParserError, match="OCR failed"):
            parse(data, "image/png")


@pytest.mark.fast
def test_parse_image_tesseract_missing_raises_parser_error() -> None:
    data = _make_png_bytes()
    import pytesseract
    with patch(
        "pytesseract.image_to_string",
        side_effect=pytesseract.TesseractNotFoundError(),
    ):
        with pytest.raises(ParserError, match="tesseract binary is not installed"):
            parse(data, "image/png")


@pytest.mark.fast
def test_parse_image_normalizes_text() -> None:
    """OCR output is normalized the same way as other parsers."""
    data = _make_png_bytes()
    with patch("pytesseract.image_to_string", return_value="line one   \n\n\n\n\nline two\t\t"):
        doc = parse(data, "image/png")

    assert doc.text == "line one\n\nline two"


@pytest.mark.fast
def test_parse_image_auto_uses_gigachat_for_noisy_tesseract(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """OCR_BACKEND=auto escalates noisy worksheet OCR to GigaChat Pro vision."""
    data = _make_png_bytes()
    monkeypatch.setenv("OCR_BACKEND", "auto")
    seen: dict[str, object] = {}

    class StubGigaChatClient:
        def __init__(self, **kwargs):  # type: ignore[no-untyped-def]
            seen["init"] = kwargs

        def extract_text_from_image(self, **kwargs):  # type: ignore[no-untyped-def]
            seen.update(kwargs)
            return "1+1=\n2+2="

    monkeypatch.setattr("apps.api.llm.gigachat_client.GigaChatClient", StubGigaChatClient)
    with patch(
        "pytesseract.image_to_string",
        return_value="| 10+2= 11455\n| B41=|\np] 6+7= |\n| 2+10= |",
    ):
        doc = parse(data, "image/png")

    assert doc.text == "1+1=\n2+2="
    assert seen["init"] == {"model": "GigaChat-2-Pro"}
    assert seen["mime_type"] == "image/png"


@pytest.mark.fast
def test_parse_image_auto_falls_back_when_gigachat_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A missing/expired Pro package should not break uploads in auto mode."""
    data = _make_png_bytes()
    monkeypatch.setenv("OCR_BACKEND", "auto")

    class StubGigaChatClient:
        def __init__(self, **kwargs):  # type: ignore[no-untyped-def]
            pass

        def extract_text_from_image(self, **kwargs):  # type: ignore[no-untyped-def]
            from apps.api.llm.base import LLMError

            raise LLMError("payment required")

    monkeypatch.setattr("apps.api.llm.gigachat_client.GigaChatClient", StubGigaChatClient)
    noisy = "| 10+2= 11455\n| B41=|\np] 6+7= |\n| 2+10= |"
    with patch("pytesseract.image_to_string", return_value=noisy):
        doc = parse(data, "image/png")

    assert doc.text == noisy


@pytest.mark.fast
def test_image_mime_types_in_supported() -> None:
    from apps.api.pipeline.parser import SUPPORTED_MIME_TYPES
    assert SUPPORTED_MIME_TYPES["image/jpeg"] == "img"
    assert SUPPORTED_MIME_TYPES["image/png"] == "img"


PPTX_MIME = "application/vnd.openxmlformats-officedocument.presentationml.presentation"


def _make_pptx(text: str) -> bytes:
    from pptx import Presentation
    from pptx.util import Inches

    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    box = slide.shapes.add_textbox(Inches(0.5), Inches(0.5), Inches(4), Inches(1))
    box.text_frame.text = text
    buf = BytesIO()
    prs.save(buf)
    return buf.getvalue()


@pytest.mark.fast
def test_parse_pptx_extracts_slide_text() -> None:
    pytest.importorskip("pptx")
    data = _make_pptx("Задача на дроби")
    doc = parse(data, PPTX_MIME)
    assert doc.source_type == "pptx"
    assert "дроби" in doc.text
    assert doc.page_count == 1
