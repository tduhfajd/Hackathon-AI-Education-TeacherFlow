"""DOCX export unit tests — Day 8."""

from __future__ import annotations

import zipfile
from io import BytesIO

import pytest

from apps.api.exports.docx import render_variant_set_docx

_PAYLOAD = {
    "title": "Квадратные уравнения",
    "subject": "math",
    "policy_version": "v1",
    "variants": [
        {"idx": 1, "content": "Решите: x + 5 = 12", "answer": "x = 7"},
        {"idx": 2, "content": "Найдите 3/4 от 60", "answer": "45"},
    ],
}


@pytest.mark.fast
def test_render_variant_set_docx_is_valid_zip() -> None:
    data = render_variant_set_docx(_PAYLOAD)
    assert data[:2] == b"PK"
    with zipfile.ZipFile(BytesIO(data)) as zf:
        assert "word/document.xml" in zf.namelist()


@pytest.mark.fast
def test_render_variant_set_docx_contains_cyrillic() -> None:
    data = render_variant_set_docx(_PAYLOAD)
    with zipfile.ZipFile(BytesIO(data)) as zf:
        xml = zf.read("word/document.xml").decode("utf-8")
    assert "Квадратные уравнения" in xml
    assert "Вариант 1" in xml
    assert "Ответы" in xml


@pytest.mark.fast
def test_render_variant_set_docx_uses_linear_fractions_uniformly() -> None:
    """Both ``common`` (1/3) and ``uncommon`` (2/15) fractions must use slash form.

    Mixing ``1⅓`` with ``1 2/15`` in the same handout looks jarring; pick one
    notation and keep it everywhere. The PDF export gives the pretty stack;
    Word users get consistent ``a/b`` until OMML is implemented.
    """
    payload = {
        **_PAYLOAD,
        "variants": [
            {
                "idx": 1,
                "content": (
                    "1) Найдите 2 3/5 + 1 2/15.\n"
                    "2) Найдите отношение: 2,8 к 1 1/3."
                ),
                "answer": "—",
            },
        ],
    }
    data = render_variant_set_docx(payload)
    with zipfile.ZipFile(BytesIO(data)) as zf:
        xml = zf.read("word/document.xml").decode("utf-8")
    assert "2 3/5" in xml
    assert "1 2/15" in xml
    assert "1 1/3" in xml
    # No leftover vulgar glyphs that would create mixed notation.
    for glyph in "⅓⅔½¾⅗⅕⅙⅛":
        assert glyph not in xml
