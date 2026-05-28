"""Stacked-fraction HTML wrapping for PDF export."""

from __future__ import annotations

import pytest

from apps.api.exports.fraction_html import wrap_fractions_for_pdf


@pytest.mark.fast
def test_wraps_simple_fraction_into_stack() -> None:
    html = "<p>Найдите 1/2 + 1/3.</p>"
    out = wrap_fractions_for_pdf(html)
    assert '<span class="frac"><span class="frac-num">1</span>' in out
    assert '<span class="frac-den">2</span></span>' in out
    assert out.count('class="frac"') == 2


@pytest.mark.fast
def test_wraps_mixed_fraction_with_integer() -> None:
    html = "<p>Найдите 2 1/3.</p>"
    out = wrap_fractions_for_pdf(html)
    assert '<span class="mixfrac">' in out
    assert '<span class="mixfrac-int">2</span>' in out
    assert '<span class="frac-num">1</span>' in out
    assert '<span class="frac-den">3</span></span></span>' in out


@pytest.mark.fast
def test_does_not_touch_html_tags_or_attributes() -> None:
    html = '<a href="/a/1/2">a/b</a>'
    out = wrap_fractions_for_pdf(html)
    # The href URL "1/2" must stay intact; only the body text "a/b" is ignored
    # (letters, not digits), so output equals input.
    assert out == html


@pytest.mark.fast
def test_skips_long_numbers_like_years() -> None:
    html = "<p>В 2024/2025 учебном году.</p>"
    out = wrap_fractions_for_pdf(html)
    assert '<span class="frac"' not in out
    assert "2024/2025" in out


@pytest.mark.fast
def test_handles_multiple_paragraphs() -> None:
    html = "<p>1/2 + 1/4.</p><p>Решите 3 5/6.</p>"
    out = wrap_fractions_for_pdf(html)
    assert out.count('class="frac"') == 3  # 1/2, 1/4, 5/6 (inside mixfrac)
    assert out.count('class="mixfrac"') == 1


@pytest.mark.fast
def test_empty_input_pass_through() -> None:
    assert wrap_fractions_for_pdf("") == ""


@pytest.mark.fast
def test_idempotent_when_no_fractions() -> None:
    html = "<p>Решите уравнение x + 5 = 12.</p>"
    assert wrap_fractions_for_pdf(html) == html


@pytest.mark.fast
def test_works_inside_list_items() -> None:
    html = (
        '<li><strong>1)</strong> Найдите 3/4 от числа 60.</li>'
    )
    out = wrap_fractions_for_pdf(html)
    assert '<strong>1)</strong>' in out
    assert '<span class="frac"><span class="frac-num">3</span>' in out
