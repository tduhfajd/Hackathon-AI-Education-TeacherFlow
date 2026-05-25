"""Profile-distance gate — deterministic axis deltas vs YAML policy thresholds."""

from __future__ import annotations

import pytest

from apps.api.llm.base import LLMError
from apps.api.pipeline import profile_distance as pd_mod
from apps.api.pipeline.profile_distance import (
    apply_profile_distance_gate,
    compute_profile_distance,
    policy_document_for_subject,
    profiles_for_variants,
)
from apps.api.pipeline.schemas import (
    AnalyzerOutput,
    DifficultyJudgeOutput,
    GeneratedVariant,
    GeneratorOutput,
    SemanticJudgeOutput,
    StructuralJudgeOutput,
    VotingDecision,
)
from apps.api.pipeline.voting import vote_on_variant


def _math_profile(**overrides: object) -> AnalyzerOutput:
    base = dict(
        subject="math",
        steps=2,
        operations=["умножение", "деление"],
        bloom_level="apply",
        lexical_complexity="A2",
        answer_form="число",
        invariants=["формат: найти дробь от числа"],
        numeric_range_class="int_0_100",
        solution_uniqueness="unique",
        cefr_level=None,
        grammar_targets=None,
    )
    base.update(overrides)
    return AnalyzerOutput.model_validate(base)


@pytest.mark.fast
def test_profile_pass_identical_profiles() -> None:
    ref = _math_profile()
    result = compute_profile_distance(reference=ref, variant=ref)
    assert result.verdict == "pass"
    assert not result.forces_repair


@pytest.mark.fast
def test_profile_fail_bloom_drift() -> None:
    ref = _math_profile(bloom_level="apply")
    var = _math_profile(bloom_level="create")
    result = compute_profile_distance(reference=ref, variant=var)
    assert result.verdict == "fail"
    assert result.forces_repair
    assert any(e.axis == "bloom_level" for e in result.exceedances)


@pytest.mark.fast
def test_profile_fail_steps_and_operations() -> None:
    ref = _math_profile(steps=2, operations=["умножение"])
    var = _math_profile(steps=5, operations=["интеграл", "предел"])
    result = compute_profile_distance(reference=ref, variant=var)
    assert result.verdict == "fail"
    assert len(result.exceedances) >= 2


@pytest.mark.fast
def test_profile_warn_single_soft_axis() -> None:
    ref = _math_profile(steps=2)
    var = _math_profile(steps=4)
    result = compute_profile_distance(reference=ref, variant=var)
    assert result.verdict == "warn"
    assert not result.forces_repair


@pytest.mark.fast
def test_profile_fail_answer_form_mismatch() -> None:
    ref = _math_profile(answer_form="число")
    var = _math_profile(answer_form="текст")
    result = compute_profile_distance(reference=ref, variant=var)
    assert result.verdict == "fail"


@pytest.mark.fast
def test_apply_gate_forces_repair_over_three_judge_pass() -> None:
    ref = _math_profile()
    var = _math_profile(bloom_level="create")
    distance = compute_profile_distance(reference=ref, variant=var)
    voted = vote_on_variant(
        variant_idx=0,
        structural=StructuralJudgeOutput(
            pass_=True, missing_invariants=[], extras=[], score=10,
            reasoning="ok",
        ),
        difficulty=DifficultyJudgeOutput(
            delta_estimate=0, pass_=True, score=10, reasoning="ok",
        ),
        semantic=SemanticJudgeOutput(
            duplicate_pairs=[], answer_collisions=[], trivial_copies=[],
            pass_=True, score=10, reasoning="ok",
        ),
    )
    assert voted.decision == "keep"
    gated = apply_profile_distance_gate(voted, distance, is_repair_attempt=False)
    assert gated.decision == "repair"
    assert any("мышлен" in r.lower() or "Bloom" in r for r in gated.reasons)


@pytest.mark.fast
def test_apply_gate_warn_downgrades_keep() -> None:
    ref = _math_profile(steps=2)
    var = _math_profile(steps=4)
    distance = compute_profile_distance(reference=ref, variant=var)
    voted = VotingDecision(variant_idx=0, decision="keep", pass_count=3, reasons=[])
    gated = apply_profile_distance_gate(voted, distance, is_repair_attempt=False)
    assert gated.decision == "warn"


@pytest.mark.fast
def test_apply_gate_fail_after_retries_needs_review() -> None:
    ref = _math_profile(bloom_level="apply")
    var = _math_profile(bloom_level="create")
    distance = compute_profile_distance(reference=ref, variant=var)
    voted = VotingDecision(variant_idx=0, decision="keep", pass_count=3, reasons=[])
    gated = apply_profile_distance_gate(voted, distance, is_repair_attempt=True)
    assert gated.decision == "needs_review"


@pytest.mark.fast
def test_english_policy_loads_cefr_threshold() -> None:
    doc = policy_document_for_subject("english")
    assert doc.policy_name == "english"
    assert "cefr_level" in doc.thresholds


@pytest.mark.fast
def test_multi_item_worksheet_skips_operations_distance() -> None:
    ref = _math_profile(operations=["умножение", "сложение", "деление"])
    var = _math_profile(operations=["умножение"])
    worksheet = "1) First task.\n2) Second task."
    with_ops = compute_profile_distance(reference=ref, variant=var)
    assert any(e.axis == "operations" for e in with_ops.exceedances)
    skipped = compute_profile_distance(
        reference=ref, variant=var, reference_text=worksheet
    )
    assert not any(e.axis == "operations" for e in skipped.exceedances)


@pytest.mark.fast
def test_profiles_for_variants_handles_batch_llm_error(monkeypatch) -> None:
    """except LLMError must not raise NameError when batch profile call fails."""

    def _boom(**_kwargs: object) -> dict[int, AnalyzerOutput]:
        raise LLMError("gigachat 429")

    monkeypatch.setattr(pd_mod, "batch_variant_profiles_lite", _boom)
    monkeypatch.setenv("LLM_BACKEND", "gigachat")

    ref = AnalyzerOutput.model_validate(
        dict(
            subject="english",
            steps=2,
            operations=["past_simple"],
            bloom_level="apply",
            lexical_complexity="A2",
            answer_form="текст",
            invariants=["grammar: past_simple"],
            cefr_level="A2",
            grammar_targets=["past_simple"],
        )
    )
    variants = GeneratorOutput(
        variants=[
            GeneratedVariant(idx=0, text="Variant A text here.", answer="a"),
            GeneratedVariant(idx=1, text="Variant B text here.", answer="b"),
        ]
    )
    profiles = profiles_for_variants(
        reference=ref,
        variants=variants,
        fixture_id="test",
        request_id=None,
    )
    assert profiles[0] is ref
    assert profiles[1] is ref
