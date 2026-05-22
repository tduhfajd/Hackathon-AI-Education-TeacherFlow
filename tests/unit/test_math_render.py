"""KaTeX math pre-render for export and display parity."""

from __future__ import annotations

import shutil

import pytest

from apps.api.exports.math_render import render_math_in_html


@pytest.mark.fast
def test_inline_dollar_delimiters_replaced_when_node_available() -> None:
    if not shutil.which("node"):
        pytest.skip("node not installed")
    html = "<p>Решите: $x^2 + 5x - 14 = 0$</p>"
    out = render_math_in_html(html)
    assert "katex" in out.lower() or "math-inline" in out
    assert "$x^2" not in out


@pytest.mark.fast
def test_tiptap_inline_math_node_replaced_when_node_available() -> None:
    if not shutil.which("node"):
        pytest.skip("node not installed")
    html = (
        '<p>Найдите <span data-type="inline-math" data-latex="\\frac{1}{2}"></span></p>'
    )
    out = render_math_in_html(html)
    assert "data-latex" not in out
    assert "katex" in out.lower() or "math-inline" in out


@pytest.mark.fast
def test_empty_html_unchanged() -> None:
    assert render_math_in_html("") == ""
    assert render_math_in_html("   ") == "   "
