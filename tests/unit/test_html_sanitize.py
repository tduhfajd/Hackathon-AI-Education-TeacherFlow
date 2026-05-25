"""HTML sanitize + plain-text extraction for rich-text columns."""

import pytest

from apps.api.exports.html_sanitize import html_to_plain_text, sanitize_html


@pytest.mark.fast
def test_sanitize_strips_script() -> None:
    raw = '<p>Hello</p><script>alert(1)</script>'
    assert "<script" not in sanitize_html(raw)
    assert "Hello" in sanitize_html(raw)


@pytest.mark.fast
def test_html_to_plain_text_preserves_list_items() -> None:
    html = "<ol><li>First</li><li>Second</li></ol>"
    plain = html_to_plain_text(html)
    assert "First" in plain
    assert "Second" in plain


@pytest.mark.fast
def test_html_to_plain_text_paragraph_breaks() -> None:
    html = "<p>Line A</p><p>Line B</p>"
    plain = html_to_plain_text(html)
    assert "Line A" in plain
    assert "Line B" in plain


@pytest.mark.fast
def test_sanitize_allows_table_and_https_image() -> None:
    raw = (
        '<table><tr><th>A</th><td>1</td></tr></table>'
        '<img src="https://example.com/x.png" alt="схема">'
        '<img src="javascript:alert(1)">'
    )
    clean = sanitize_html(raw)
    assert "<table>" in clean
    assert "https://example.com/x.png" in clean
    assert "javascript:" not in clean


@pytest.mark.fast
def test_html_to_plain_text_preserves_tiptap_math() -> None:
    html = (
        '<p>Для уравнения '
        '<span data-type="inline-math" data-latex="2x^2 - 3x + 1 = 0"></span> '
        "вычислите дискриминант.</p>"
    )
    plain = html_to_plain_text(html)
    assert "$2x^2 - 3x + 1 = 0$" in plain
    assert "вычислите дискриминант" in plain


@pytest.mark.fast
def test_html_to_plain_text_table_cells() -> None:
    html = "<table><tr><td>Условие</td><td>Ответ</td></tr></table>"
    plain = html_to_plain_text(html)
    assert "Условие" in plain
    assert "Ответ" in plain
