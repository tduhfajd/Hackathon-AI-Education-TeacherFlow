"""Variation type normalization and prompt formatting."""

from __future__ import annotations

import pytest

from apps.api.pipeline.variation_types import (
    DEFAULT_VARIATION_TYPES,
    format_variation_types_for_prompt,
    normalize_variation_types,
)
from apps.api.routes.variants import CreateVariantSetRequest, _canonical_params


@pytest.mark.fast
def test_normalize_defaults_when_missing() -> None:
    assert normalize_variation_types(None) == DEFAULT_VARIATION_TYPES


@pytest.mark.fast
def test_normalize_dedupes_and_sorts() -> None:
    assert normalize_variation_types(["context", "numbers", "context"]) == [
        "context",
        "numbers",
    ]


@pytest.mark.fast
def test_format_prompt_lists_selected_only() -> None:
    text = format_variation_types_for_prompt(["numbers"])
    assert "только выбранные" in text
    assert "числовых" in text
    assert "контекста сюжета" not in text


@pytest.mark.fast
def test_format_prompt_warns_when_locked_fragments() -> None:
    text = format_variation_types_for_prompt(
        ["numbers", "context", "synonyms"],
        locked_fragments=["Ответ поясните."],
    )
    assert "зафиксированные" in text.lower()


@pytest.mark.fast
def test_canonical_params_includes_variation_types() -> None:
    body = CreateVariantSetRequest(
        task_id=1,
        n_variants=3,
        fixture_id="user-1",
        variation_types=["context", "numbers"],
    )
    canonical = _canonical_params(body)
    assert canonical["variation_types"] == ["context", "numbers"]
