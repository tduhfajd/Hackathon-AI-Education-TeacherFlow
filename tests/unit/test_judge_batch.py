"""Batched judges (plan P3-A)."""

from __future__ import annotations

import pytest

from apps.api.pipeline import judge_runner
from apps.api.pipeline.cheap_gates import CheapGateReport, GateVerdict
from apps.api.pipeline.judges import structural_batch as structural_batch_mod
from apps.api.pipeline.judges import structural as structural_mod
from apps.api.pipeline.schemas import AnalyzerOutput, GeneratedVariant, GeneratorOutput
from apps.api.policies.loader import load_policy_document


@pytest.mark.fast
def test_structural_batch_fake_matches_singles(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_BACKEND", "fake")
    profile = AnalyzerOutput(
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
    variants = GeneratorOutput(
        variants=[
            GeneratedVariant(idx=0, text="A", answer="1"),
            GeneratedVariant(idx=1, text="B", answer="2"),
            GeneratedVariant(idx=2, text="C", answer="3"),
        ]
    )
    batch = structural_batch_mod.structural_batch_judge(
        analyzer_output=profile,
        variants=variants,
        fixture_id="m01",
    )
    for i, verdict in enumerate(batch):
        single = structural_mod.structural_judge(
            analyzer_output=profile,
            variant_text=variants.variants[i].text,
            fixture_id="m01",
            variant_idx=i,
        )
        assert verdict.pass_ == single.pass_
        assert verdict.score == single.score


@pytest.mark.fast
def test_batch_mode_uses_two_structural_calls_not_six(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LLM_BACKEND", "fake")
    monkeypatch.setenv("JUDGE_BATCH_MODE", "1")

    batch_calls = {"n": 0}
    single_calls = {"n": 0}
    real_batch = structural_batch_mod.structural_batch_judge
    real_single = structural_mod.structural_judge

    def spy_batch(**kwargs: object) -> list:
        batch_calls["n"] += 1
        return real_batch(**kwargs)  # type: ignore[arg-type]

    def spy_single(**kwargs: object) -> object:
        single_calls["n"] += 1
        return real_single(**kwargs)  # type: ignore[arg-type]

    def _force_llm_judges(**_: object) -> CheapGateReport:
        fail = GateVerdict(passed=False, detail="test")
        return CheapGateReport(
            answer_collisions=fail,
            text_near_duplicates=GateVerdict(passed=True),
            invariant_hints=fail,
            math_answer_class=fail,
            numbered_item_count=GateVerdict(passed=True),
            locked_fragments=GateVerdict(passed=True),
        )

    monkeypatch.setattr(judge_runner, "run_cheap_gates", _force_llm_judges)
    monkeypatch.setattr(judge_runner, "structural_batch_judge", spy_batch)
    monkeypatch.setattr(judge_runner, "structural_judge", spy_single)

    profile = AnalyzerOutput(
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
    variants = GeneratorOutput(
        variants=[
            GeneratedVariant(idx=0, text="A", answer="1"),
            GeneratedVariant(idx=1, text="B", answer="2"),
            GeneratedVariant(idx=2, text="C", answer="3"),
        ]
    )
    policy = load_policy_document("math")
    judge_runner.run_judges(
        reference_text="ref",
        profile=profile,
        variants=variants,
        fixture_id="m01",
        request_id=None,
        policy=policy,
        quality_mode="full",
    )

    assert batch_calls["n"] == 1
    assert single_calls["n"] == 0


@pytest.mark.fast
def test_judge_batch_mode_env_toggle() -> None:
    import os

    os.environ["JUDGE_BATCH_MODE"] = "1"
    assert judge_runner.judge_batch_mode_enabled() is True
    os.environ["JUDGE_BATCH_MODE"] = "0"
    assert judge_runner.judge_batch_mode_enabled() is False
    os.environ.pop("JUDGE_BATCH_MODE", None)
