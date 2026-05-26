"""Unit tests for teacher-controlled generation params normalization."""

from __future__ import annotations

import pytest

from apps.api.pipeline.generation_params import (
    format_locked_fragments_for_prompt,
    format_number_range_for_prompt,
    normalize_locked_fragments,
    normalize_number_range,
)

pytestmark = pytest.mark.fast


def test_normalize_locked_fragments_dedupes_and_caps() -> None:
    raw = ["  foo ", "foo", "bar", ""]
    assert normalize_locked_fragments(raw) == ["foo", "bar"]


def test_normalize_number_range_swaps_min_max() -> None:
    assert normalize_number_range({"kind": "int", "min": 100, "max": 1}) == {
        "kind": "int",
        "min": 1.0,
        "max": 100.0,
    }


def test_format_locked_fragments_empty() -> None:
    assert "Нет жёстко" in format_locked_fragments_for_prompt([])


def test_format_locked_fragments_forbids_synonyms() -> None:
    text = format_locked_fragments_for_prompt(["Ответ поясните."])
    assert "дословно" in text
    assert "синоним" in text.lower()


def test_format_number_range_with_bounds() -> None:
    text = format_number_range_for_prompt({"kind": "fraction", "min": 0.5, "max": 2})
    assert "дроби" in text
    assert "0.5" in text
