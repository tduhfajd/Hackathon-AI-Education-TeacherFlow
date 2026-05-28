"""Caret math → $...$ normalization for KaTeX display."""

import pytest

from apps.api.exports.math_delimiters import (
    ensure_space_before_inline_math,
    normalize_answer_math,
    normalize_caret_math_delimiters,
    reference_uses_latex_delimiters,
    repair_json_latex_escapes,
    simplify_fractions_for_print,
    wrap_bare_latex_expressions,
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
def test_inserts_space_before_dollar_after_colon() -> None:
    raw = "Решите уравнение:$x^2 = 49$"
    out = ensure_space_before_inline_math(raw)
    assert "уравнение: $x^2" in out


@pytest.mark.fast
def test_wraps_simple_power_equation_not_only_zero() -> None:
    raw = "Решите уравнение: x^2 = 49. Найдите решение уравнения: y^2 = 81"
    out = normalize_caret_math_delimiters(raw)
    assert "$x^2 = 49$" in out
    assert "$y^2 = 81$" in out


@pytest.mark.fast
def test_wraps_bare_sqrt() -> None:
    raw = "Вычислите: \\sqrt{64} + 2^3"
    out = normalize_caret_math_delimiters(raw)
    assert "$\\sqrt{64}$" in out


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


@pytest.mark.fast
def test_repair_json_latex_escapes_fixes_form_feed_frac() -> None:
    broken = "Вычислите \x0crac{4x + 7}{2} при x=3"
    assert repair_json_latex_escapes(broken) == "Вычислите \\frac{4x + 7}{2} при x=3"


@pytest.mark.fast
def test_repair_json_latex_escapes_fixes_carriage_return_right() -> None:
    broken = "2) \\left( \\frac{5}{6} - \\frac{1}{4} \x0dight) \\cdot \\frac{12}{11}"
    fixed = repair_json_latex_escapes(broken)
    assert "\\right)" in fixed
    assert "\x0d" not in fixed


@pytest.mark.fast
def test_normalize_wraps_bare_frac_after_json_repair() -> None:
    raw = "2) Значение \x0crac{4x + 3}{3} при $x = 5$."
    out = normalize_caret_math_delimiters(raw)
    assert "$\\frac{4x + 3}{3}$" in out


@pytest.mark.fast
def test_normalize_answer_math_wraps_pm() -> None:
    out = normalize_answer_math(r"x = \pm 5")
    assert out == "$x = \\pm 5$"


@pytest.mark.fast
def test_wrap_bare_latex_expressions_skips_already_wrapped() -> None:
    raw = "Уже $\\\\frac{1}{2}$ и голый \\frac{2}{3}."
    out = wrap_bare_latex_expressions(raw)
    assert out.count("$") == 4
    assert "$\\frac{2}{3}$" in out


@pytest.mark.fast
def test_wrap_bare_latex_expressions_wraps_left_right_group() -> None:
    raw = r"2) \left( \frac{5}{6} - \frac{1}{4} \right) · \frac{12}{11}."
    out = wrap_bare_latex_expressions(raw)
    assert r"$\left( \frac{5}{6} - \frac{1}{4} \right)$" in out
    assert out.count("$") == 4  # left/right group + trailing fraction


@pytest.mark.fast
def test_normalize_caret_math_wraps_left_right_group() -> None:
    raw = r"2) \left( \frac{5}{6} - \frac{1}{4} \right) · \frac{12}{11}."
    out = normalize_caret_math_delimiters(raw)
    assert r"$\left( \frac{5}{6} - \frac{1}{4} \right)$" in out


@pytest.mark.fast
def test_normalize_does_not_nest_dollars_inside_ocr_equation() -> None:
    """OCR often wraps a full proportion in one $…$; inner \\frac must not get extra $."""
    raw = (
        "1) Решите уравнение: $a : 1\\frac{5}{8} = 2\\frac{7}{9} : 1\\frac{29}{36}$."
    )
    out = normalize_caret_math_delimiters(raw)
    assert out.count("$") == 2
    assert "$\\frac{5}{8}$" not in out
    assert "1\\frac{5}{8}" in out


@pytest.mark.fast
def test_normalize_repairs_form_feed_inside_dollar_wrapped_equation() -> None:
    broken = "1) $a : 1\x0crac{5}{8} = 2\x0crac{7}{9} : 1\x0crac{29}{36}$."
    out = normalize_caret_math_delimiters(broken)
    assert "\x0c" not in out
    assert "1\\frac{5}{8}" in out
    assert out.count("$") == 2


@pytest.mark.fast
def test_simplify_fractions_for_print_compacts_mixed_fraction() -> None:
    raw = r"б) 2,8 к 1 \frac{1}{3}."
    out = simplify_fractions_for_print(raw)
    assert "2,8 к 1 1/3" in out


@pytest.mark.fast
def test_simplify_fractions_for_print_strips_left_right_and_cdot() -> None:
    raw = r"2) \left( \frac{3}{5} - \frac{1}{2} \right) \cdot \frac{5}{6}."
    out = simplify_fractions_for_print(raw)
    assert r"\left" not in out
    assert r"\right" not in out
    assert r"\cdot" not in out
    assert r"\frac" not in out
    assert "( 3/5 - 1/2 ) · 5/6." in out


@pytest.mark.fast
def test_simplify_fractions_for_print_replaces_pm_and_times() -> None:
    raw = r"$x = \pm 5$ и $a \times b$"
    out = simplify_fractions_for_print(raw)
    assert "\\pm" not in out
    assert "\\times" not in out
    assert "±" in out
    assert "×" in out


@pytest.mark.fast
def test_simplify_fractions_for_print_drops_redundant_dollars() -> None:
    raw = r"Найдите $\frac{1}{2}$ + $\frac{2}{3}$"
    out = simplify_fractions_for_print(raw)
    assert "$" not in out
    assert "1/2" in out
    assert "2/3" in out
