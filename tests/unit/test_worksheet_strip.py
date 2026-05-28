"""Unit tests for worksheet header stripping."""

import pytest

from apps.api.pipeline.worksheet_strip import (
    strip_trailing_answer_block,
    strip_worksheet_boilerplate,
    variant_body_html,
    variant_body_html_for_export,
)

_SAMPLE_WITH_HEADER = """Самостоятельная работа № 5. Задачи на десятичные дроби
Математика, 6 класс
Вариант 2
Фамилия, имя: _________________________   Класс: _____
Name: _________________________ Date: __________
Решите следующие задачи. Ответьте числом или кратким решением, где нужно.
1) Сложите: 2,35 + 1,48.
2) Вычислите: 5,6 − 2,75."""

_EXPECTED_BODY = """1) Сложите: 2,35 + 1,48.
2) Вычислите: 5,6 − 2,75."""


@pytest.mark.fast
def test_strip_russian_worksheet_header() -> None:
    assert strip_worksheet_boilerplate(_SAMPLE_WITH_HEADER) == _EXPECTED_BODY


@pytest.mark.fast
def test_strip_keeps_section_header() -> None:
    text = """Вариант 1
Часть A. Найдите значение выражения
1) 2 + 2
2) 3 + 3"""
    assert strip_worksheet_boilerplate(text) == (
        "Часть A. Найдите значение выражения\n1) 2 + 2\n2) 3 + 3"
    )


@pytest.mark.fast
def test_strip_plain_tasks_unchanged() -> None:
    plain = "1) Solve: 2x + 1 = 5.\n2) Solve: 3y - 2 = 7."
    assert strip_worksheet_boilerplate(plain) == plain


@pytest.mark.fast
def test_variant_body_html_strips_before_format() -> None:
    html = variant_body_html(_SAMPLE_WITH_HEADER, None)
    assert "Самостоятельная" not in html
    assert "Name:" not in html
    assert "2,35" in html
    assert '<ol class="task-items">' not in html
    assert "<strong>1)</strong>" in html


_LEAKED_ANSWERS = """1) Найдите отношение: а) 256 к 4; б) 2,8 к 1 .
2) У Дениса есть 9 мячей, а у Кирилла — 15 мячей.
3) Длина стороны первого квадрата — 30 см, а второго — 90 см.
1)
53%
2)
47%
3)
9:1"""


@pytest.mark.fast
def test_strip_trailing_orphan_answer_numbering() -> None:
    body = strip_worksheet_boilerplate(_LEAKED_ANSWERS)
    assert body.count("1)") == 1
    assert "53%" not in body
    assert "9:1" not in body


@pytest.mark.fast
def test_strip_trailing_answer_section_header() -> None:
    text = "1) Task one.\n2) Task two.\nОтветы:\n1) foo\n2) bar"
    assert strip_trailing_answer_block(text) == "1) Task one.\n2) Task two."


@pytest.mark.fast
def test_variant_body_html_drops_leaked_answer_tail() -> None:
    html = variant_body_html(_LEAKED_ANSWERS, None)
    assert "53%" not in html
    assert "9:1" not in html
    assert "256 к 4" in html


@pytest.mark.fast
def test_variant_body_html_for_export_simplifies_latex() -> None:
    text = r"2) \left( \frac{5}{6} - \frac{1}{4} \right) \cdot \frac{12}{11}"
    html = variant_body_html_for_export(text, None)
    # PDF/DOCX path strips \left / \right / \cdot and converts \frac → a/b;
    # the PDF then wraps a/b into CSS-flex spans (handled in payload.py).
    assert r"\left" not in html
    assert r"\right" not in html
    assert r"\cdot" not in html
    assert r"\frac" not in html
    assert "5/6" in html
    assert "12/11" in html
    assert "·" in html
