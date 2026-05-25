"""Goldset schema doc stays aligned with multi-subject discovery."""

from __future__ import annotations

from pathlib import Path

import pytest

pytestmark = pytest.mark.fast

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "docs" / "goldset" / "schema.md"


def test_schema_doc_describes_multi_subject_layout() -> None:
    text = SCHEMA_PATH.read_text(encoding="utf-8")
    assert "docs/goldset/<subject-dir>" in text or "subject-dir" in text
    assert "blocking_subject_dirs" in text
    assert "russian_language" in text
    assert "biology" in text
    assert '{math,english}' not in text
    assert "math | english" not in text or "enum `math`" not in text
