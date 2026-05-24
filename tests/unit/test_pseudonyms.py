"""Fast tests for class pseudonym helpers."""

from __future__ import annotations

import io
import random

import pytest

from docx import Document

from apps.api.classes.pseudonyms import (
    generate_pseudonyms,
    parse_display_names,
    parse_names_from_docx,
)


@pytest.mark.fast
def test_parse_display_names_splits_lines_and_commas() -> None:
    text = "Анна\nБорис, Вера; Глеб"
    assert parse_display_names(text) == ["Анна", "Борис", "Вера", "Глеб"]


@pytest.mark.fast
def test_parse_display_names_dedupes_case_insensitive() -> None:
    assert parse_display_names("анна\nАнна") == ["анна"]


@pytest.mark.fast
def test_generate_pseudonyms_count_and_unique() -> None:
    names = generate_pseudonyms(25, rng=random.Random(42))
    assert len(names) == 25
    assert len(set(names)) == 25


@pytest.mark.fast
def test_parse_names_from_docx_paragraphs() -> None:
    buf = io.BytesIO()
    doc = Document()
    doc.add_paragraph("Анна В.")
    doc.add_paragraph("Борис М.")
    doc.save(buf)
    assert parse_names_from_docx(buf.getvalue()) == ["Анна В.", "Борис М."]


@pytest.mark.fast
def test_generate_pseudonyms_fallback_for_large_count() -> None:
    names = generate_pseudonyms(55, rng=random.Random(1))
    assert len(names) == 55
    assert any(n.startswith("Ученик ") for n in names)
