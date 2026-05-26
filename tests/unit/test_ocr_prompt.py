"""OCR prompt contract — fractions and task boundaries."""

from __future__ import annotations

import pytest

from apps.api.llm.base import load_prompt_content

pytestmark = pytest.mark.fast


def test_ocr_prompt_requires_fraction_slash_not_digit_runs() -> None:
    body = load_prompt_content("ocr")
    assert "2/7" in body
    assert "2 3 6" in body  # listed as anti-pattern
    assert "каждое задание" in body.lower() or "Каждое задание" in body
    assert "\\n" in body  # must not emit literal backslash-n
    assert "x^2" in body
    assert r"\sqrt{" in body
    assert r"\frac{" in body
    assert r"\sin" in body
    assert r"\begin{cases}" in body
    assert "KaTeX" in body or "LaTeX" in body


def test_ocr_prompt_has_version_frontmatter() -> None:
    from apps.api.llm.base import PROMPTS_DIR

    raw = (PROMPTS_DIR / "ocr.md").read_text(encoding="utf-8")
    assert raw.startswith("---")
    assert "version:" in raw
