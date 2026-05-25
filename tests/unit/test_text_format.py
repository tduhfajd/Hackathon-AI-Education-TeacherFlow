"""Unit tests for worksheet plain-text → HTML formatting."""

from __future__ import annotations

import pytest

from apps.api.exports.text_format import format_plain_text_to_html

pytestmark = pytest.mark.fast


_SAMPLE = """Математика, 5 класс
Фамилия, имя: _________________________

Часть A. Найдите значение выражения
1) Найдите 1/2 от числа 48.
2) Найдите 3/4 от числа 60.

Часть B. Сравните дроби
5) Сравните 3/8 и 1/4.
"""


def test_numbered_lines_become_ordered_list() -> None:
    html = format_plain_text_to_html(_SAMPLE)
    assert '<ol class="task-items">' in html
    assert '<li value="1"><strong>1)</strong> Найдите 1/2 от числа 48.</li>' in html
    assert '<li value="2"><strong>2)</strong> Найдите 3/4 от числа 60.</li>' in html


def test_section_headings_render_bold() -> None:
    html = format_plain_text_to_html(_SAMPLE)
    assert 'class="section-heading"' in html
    assert "Часть A." in html


def test_empty_string_returns_empty_paragraph() -> None:
    assert format_plain_text_to_html("   ") == "<p></p>"


def test_english_sections_get_separate_lists_with_multiple_items() -> None:
    """Each block keeps one <ol> so list markers are 1,2,… not all 1."""
    text = """A. Fill in the blank
1) Emma helped her brother.
2) They visited Moscow.

B. Arrange the words
6) drank / water / they
7) played / football / we"""
    html = format_plain_text_to_html(text)
    assert html.count('<ol class="task-items">') == 2
    assert '<li value="1"><strong>1)</strong> Emma helped her brother.</li>' in html
    assert '<li value="2"><strong>2)</strong> They visited Moscow.</li>' in html
    assert '<li value="6"><strong>6)</strong> drank / water / they</li>' in html
