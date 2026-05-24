"""Fast tests for class roster import parsing."""

from __future__ import annotations

import io

import pytest
from docx import Document

from apps.api.classes.roster_import import parse_display_names, parse_names_from_docx


@pytest.mark.fast
def test_parse_display_names_splits_lines_and_commas() -> None:
    text = "Анна\nБорис, Вера; Глеб"
    assert parse_display_names(text) == ["Анна", "Борис", "Вера", "Глеб"]


@pytest.mark.fast
def test_parse_display_names_dedupes_case_insensitive() -> None:
    assert parse_display_names("анна\nАнна") == ["анна"]


@pytest.mark.fast
def test_parse_names_from_docx_paragraphs() -> None:
    buf = io.BytesIO()
    doc = Document()
    doc.add_paragraph("Анна В.")
    doc.add_paragraph("Борис М.")
    doc.save(buf)
    assert parse_names_from_docx(buf.getvalue()) == ["Анна В.", "Борис М."]
