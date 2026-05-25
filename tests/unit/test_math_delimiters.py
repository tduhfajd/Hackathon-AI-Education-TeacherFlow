"""Caret math → $...$ normalization for KaTeX display."""

import pytest

from apps.api.exports.math_delimiters import (
    normalize_caret_math_delimiters,
    reference_uses_latex_delimiters,
)


@pytest.mark.fast
def test_wraps_quadratic_without_delimiters() -> None:
    raw = "Для уравнения 3x^2 - 4x + 1 = 0 вычислите дискриминант."
    out = normalize_caret_math_delimiters(raw)
    assert "$3x^2 - 4x + 1 = 0$" in out


@pytest.mark.fast
def test_wraps_second_equation_in_line() -> None:
    raw = (
        "Найдите корни уравнения x^2 - 9x + 20 = 0. "
        "Вычислите дискриминант уравнения 4x^2 - 5x + 1 = 0."
    )
    out = normalize_caret_math_delimiters(raw)
    assert "$x^2 - 9x + 20 = 0$" in out
    assert "$4x^2 - 5x + 1 = 0$" in out


@pytest.mark.fast
def test_leaves_existing_dollar_delimiters() -> None:
    raw = "Решите $x^2 + 1 = 0$ и $2x^2 - 3 = 0$."
    out = normalize_caret_math_delimiters(raw)
    assert out.count("$") == 4


@pytest.mark.fast
def test_reference_uses_latex_delimiters() -> None:
    assert reference_uses_latex_delimiters("Решите $$x^2 - 1 = 0$$")
    assert reference_uses_latex_delimiters("Найдите $x+1$")
    assert not reference_uses_latex_delimiters("Решите x^2 - 1 = 0")
