"""Unit tests for worksheet plain-text → HTML formatting."""

from __future__ import annotations

import pytest

from apps.api.exports.text_format import (
    format_plain_text_to_html,
    normalize_worksheet_line_breaks,
)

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
    assert "<li><strong>1)</strong> Найдите 1/2 от числа 48.</li>" in html
    assert "<li><strong>2)</strong> Найдите 3/4 от числа 60.</li>" in html
    assert 'value="' not in html


def test_section_headings_render_bold() -> None:
    html = format_plain_text_to_html(_SAMPLE)
    assert 'class="section-heading"' in html
    assert "Часть A." in html


def test_empty_string_returns_empty_paragraph() -> None:
    assert format_plain_text_to_html("   ") == "<p></p>"


def test_literal_backslash_n_splits_numbered_tasks() -> None:
    """GigaChat sometimes emits ``\\n2)`` inside one line — must become separate tasks."""
    text = (
        "1) Найдите отношение: а) 432 к 9; б) 3,6 к 2 .\\n"
        "2) У Светы есть 9 игрушек.\\n"
        "3) Длина стороны — 50 см."
    )
    normalized = normalize_worksheet_line_breaks(text)
    assert "\n2)" in normalized
    assert "\\n" not in normalized
    html = format_plain_text_to_html(text)
    assert "\\n" not in html
    assert html.count("<li>") == 3
    assert "3,6 к 2" in html.split("<li><strong>2)")[0]


def test_double_backslash_before_number_splits_tasks() -> None:
    """Generator may emit ``\\\\2)`` as a pseudo line break between tasks."""
    text = (
        r"1) Вычислите: \frac{5}{8} - \frac{3}{4} \cdot \frac{2}{15}\\2) "
        r"\left(\frac{3}{5}-\frac{1}{3}\right)\cdot\frac{15}{4}"
    )
    normalized = normalize_worksheet_line_breaks(text)
    assert "\n2)" in normalized
    html = format_plain_text_to_html(text)
    assert html.count("<li>") == 2


def test_sub_items_stay_inside_same_list_item() -> None:
    """а)/б) lines must not become a separate <p> (WeasyPrint overlap in PDF)."""
    text = """1) Найдите отношение:
а) 256 к 4;
б) 4,8 к 3 .
— 15 марок.
2) У Дениса есть 9 мячей."""
    html = format_plain_text_to_html(text)
    first_item = html.split("<li><strong>2)")[0]
    assert "— 15 марок" in first_item
    assert "б) 4,8 к 3" in first_item
    assert "<p>а)" not in html
    assert html.count('<ol class="task-items">') == 1


def test_numbered_dot_preserves_delimiter_not_paren() -> None:
    text = "1. Найдите:\nа) 2/7 от 14."
    html = format_plain_text_to_html(text)
    assert "<strong>1.</strong>" in html
    assert "<strong>1)</strong>" not in html


def test_print_friendly_math_uses_slash_not_frac_dollars() -> None:
    text = r"1. Найдите: а) $\frac{2}{7}$ от 60."
    html = format_plain_text_to_html(text, print_friendly_math=True)
    assert "2/7" in html
    assert r"\frac" not in html
    assert "$" not in html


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
    assert "<li><strong>1)</strong> Emma helped her brother.</li>" in html
    assert "<li><strong>2)</strong> They visited Moscow.</li>" in html
    assert "<li><strong>6)</strong> drank / water / they</li>" in html
