"""Profile batch lite fallback (plan P2-C)."""

from __future__ import annotations

import pytest

from apps.api.pipeline.profile_batch import batch_variant_profiles_lite
from apps.api.pipeline.schemas import AnalyzerOutput, GeneratedVariant


@pytest.mark.fast
def test_batch_fake_uses_reference_axes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_BACKEND", "fake")
    ref = AnalyzerOutput(
        subject="math",
        steps=2,
        operations=["умножение"],
        bloom_level="apply",
        lexical_complexity="A2",
        answer_form="число",
        invariants=["x"],
        numeric_range_class="int_0_100",
        solution_uniqueness="unique",
    )
    variants = [
        GeneratedVariant(idx=0, text="A", answer="1"),
        GeneratedVariant(idx=1, text="B", answer="2"),
    ]
    out = batch_variant_profiles_lite(
        reference=ref,
        variants=variants,
        fixture_id="m01",
    )
    assert len(out) == 2
    assert out[0].steps == 2
    assert out[1].bloom_level == "apply"
