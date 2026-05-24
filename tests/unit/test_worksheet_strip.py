"""Unit tests for worksheet header stripping."""

import pytest

from apps.api.pipeline.worksheet_strip import strip_worksheet_boilerplate, variant_body_html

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
