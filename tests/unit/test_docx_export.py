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
def test_render_variant_set_docx_keeps_mixed_fractions_linear() -> None:
    payload = {
        **_PAYLOAD,
        "variants": [
            {"idx": 1, "content": "Найдите отношение: 2,8 к 1 1/3", "answer": "—"},
        ],
    }
    data = render_variant_set_docx(payload)
    with zipfile.ZipFile(BytesIO(data)) as zf:
        xml = zf.read("word/document.xml").decode("utf-8")
    assert "2,8 к 1 1/3" in xml
