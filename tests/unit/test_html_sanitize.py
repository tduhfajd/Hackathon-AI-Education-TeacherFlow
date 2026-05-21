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
