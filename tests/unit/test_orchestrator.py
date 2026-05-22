"""Orchestrator tests — end-to-end pipeline wiring.

Day 3 PR #16. Covers:
  - Happy path on m01 with fake backend → 3 keep + pass_rate 1.0
  - Repair loop triggers when a judge fails on first attempt
  - needs_review when retries exhausted but variants still fail
"""

from __future__ import annotations

import pytest

from apps.api.pipeline import orchestrator
from apps.api.pipeline.orchestrator import MAX_REPAIR_RETRIES, run_pipeline, run_single_regenerate
from apps.api.pipeline.schemas import (
    AnalyzerOutput,
    DifficultyJudgeOutput,
    GeneratedVariant,
    GeneratorOutput,
    StructuralJudgeOutput,
)


@pytest.mark.fast
def test_run_pipeline_reports_progress_steps(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_BACKEND", "fake")
    seen: list[str] = []
    run_pipeline(
        task_text="Найдите 3/4 от числа 60.",
        expected_answer="45",
        n_variants=3,
        fixture_id="m01",
        on_step=seen.append,
    )
    assert seen[0] == "analyze"
    assert "generate" in seen
    assert "judge" in seen
    assert "profile_check" in seen


@pytest.mark.fast
def test_run_pipeline_m01_happy_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_BACKEND", "fake")
    result = run_pipeline(
        task_text="Найдите 3/4 от числа 60.",
        expected_answer="45",
        n_variants=3,
        fixture_id="m01",
    )
    assert len(result.decisions) == 3
    assert [d.decision for d in result.decisions] == ["keep", "keep", "keep"]
    assert result.pass_rate == 1.0
    assert result.repair_attempts == 0
    assert result.profile.steps == 2
    assert len(result.variants.variants) == 3


@pytest.mark.fast
def test_pipeline_result_pass_rate_includes_warn() -> None:
    """pass_rate counts keep + warn as accepted (only repair/needs_review hurt)."""
    from apps.api.pipeline.orchestrator import PipelineResult
    from apps.api.pipeline.schemas import VotingDecision

    decisions = [
        VotingDecision(variant_idx=0, decision="keep", pass_count=3, reasons=[]),
        VotingDecision(variant_idx=1, decision="warn", pass_count=2, reasons=["x"]),
        VotingDecision(variant_idx=2, decision="repair", pass_count=1, reasons=["y"]),
    ]
    r = PipelineResult.__new__(PipelineResult)
    r.decisions = decisions
    assert r.pass_rate == pytest.approx(2 / 3)


@pytest.mark.fast
def test_pipeline_result_pass_rate_empty() -> None:
    from apps.api.pipeline.orchestrator import PipelineResult

    r = PipelineResult.__new__(PipelineResult)
    r.decisions = []
    assert r.pass_rate == 0.0


@pytest.mark.fast
def test_repair_loop_exhausts_retries_then_needs_review(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Two judges fail → pass_count=1 → repair on attempts 0..3, needs_review on attempt 4."""
    monkeypatch.setenv("LLM_BACKEND", "fake")

    bad_structural = StructuralJudgeOutput.model_validate({
        "pass": False,
        "missing_invariants": ["формат изменён"],
        "extras": [],
        "score": 3,
        "reasoning": "Always fails for this test.",
    })
    bad_difficulty = DifficultyJudgeOutput.model_validate({
        "delta_estimate": 2,
        "pass": False,
        "score": 4,
        "reasoning": "Notably harder.",
    })

    s_calls = {"n": 0}
    d_calls = {"n": 0}

    def fail_structural(**_):
        s_calls["n"] += 1
        return bad_structural

    def fail_difficulty(**_):
        d_calls["n"] += 1
        return bad_difficulty

    monkeypatch.setattr(orchestrator, "structural_judge", fail_structural)
    monkeypatch.setattr(orchestrator, "difficulty_judge", fail_difficulty)

    generate_calls: list[dict[str, object]] = []
    real_generate = orchestrator.generate

    def spy_generate(**kwargs: object) -> GeneratorOutput:
        generate_calls.append(kwargs)
        return real_generate(**kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(orchestrator, "generate", spy_generate)

    result = run_pipeline(
        task_text="Найдите 3/4 от числа 60.",
        expected_answer="45",
        n_variants=3,
        fixture_id="m01",
    )

    assert result.repair_attempts == MAX_REPAIR_RETRIES
    assert all(d.decision == "needs_review" for d in result.decisions)
    # Each judge ran once per variant per attempt: 3 × (4 retries + 1 initial) = 15
    assert s_calls["n"] == 3 * (MAX_REPAIR_RETRIES + 1)
    assert d_calls["n"] == 3 * (MAX_REPAIR_RETRIES + 1)
    assert result.pass_rate == 0.0
    assert len(generate_calls) == MAX_REPAIR_RETRIES + 1
    assert generate_calls[0].get("repair_notes") is None
    for retry_call in generate_calls[1:]:
        notes = retry_call.get("repair_notes")
        assert isinstance(notes, str)
        assert "Вариант" in notes
        assert "Структура" in notes or "Сложность" in notes


@pytest.mark.fast
def test_profile_distance_forces_repair_when_judges_pass(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Strict bloom drift in deterministic gate → repair even if all judges pass."""
    monkeypatch.setenv("LLM_BACKEND", "fake")

    ref = AnalyzerOutput(
        subject="math",
        steps=2,
        operations=["умножение", "деление"],
        bloom_level="apply",
        lexical_complexity="A2",
        answer_form="число",
        invariants=["задача на дроби"],
        numeric_range_class="int_0_100",
        solution_uniqueness="unique",
    )
    drifted = ref.model_copy(update={"bloom_level": "create"})

    def _drifted_profiles(**kwargs: object) -> dict[int, AnalyzerOutput]:
        variants = kwargs["variants"]
        assert isinstance(variants, GeneratorOutput)
        return {v.idx: drifted for v in variants.variants}

    monkeypatch.setattr(orchestrator, "analyze_variant_profiles", _drifted_profiles)

    result = run_pipeline(
        task_text="Найдите 3/4 от числа 60.",
        expected_answer="45",
        n_variants=3,
        fixture_id="m01",
    )
    assert result.repair_attempts >= 1
    assert any(d.decision in ("repair", "needs_review") for d in result.decisions)
    assert any(
        "эталон" in r.lower() or "вариант" in r.lower()
        for d in result.decisions
        for r in d.reasons
    )


@pytest.mark.fast
def test_repair_loop_exits_early_on_full_pass(monkeypatch: pytest.MonkeyPatch) -> None:
    """No repair needed → repair_attempts stays at 0."""
    monkeypatch.setenv("LLM_BACKEND", "fake")
    result = run_pipeline(
        task_text="Найдите 3/4 от числа 60.",
        expected_answer="45",
        n_variants=3,
        fixture_id="m01",
    )
    assert result.repair_attempts == 0
    assert all(d.decision == "keep" for d in result.decisions)


# --- run_single_regenerate (Day 6) ------------------------------------------

@pytest.mark.fast
def test_run_single_regenerate_happy_path(monkeypatch: pytest.MonkeyPatch) -> None:
    """Regenerate one variant — returns a SingleRegenerateResult with correct idx."""
    monkeypatch.setenv("LLM_BACKEND", "fake")

    profile = AnalyzerOutput(
        subject="math",
        steps=2,
        operations=["умножение", "деление"],
        bloom_level="apply",
        lexical_complexity="A2",
        answer_form="число",
        invariants=["задача на дроби", "формат: a/b от c"],
        numeric_range_class="int_0_100",
        solution_uniqueness="unique",
    )
    all_variants = GeneratorOutput(
        variants=[
            GeneratedVariant(idx=0, text="Найдите 2/5 от числа 80.", answer="32"),
            GeneratedVariant(idx=1, text="Найдите 3/8 от числа 56.", answer="21"),
            GeneratedVariant(idx=2, text="Найдите 5/6 от числа 42.", answer="35"),
        ]
    )

    result = run_single_regenerate(
        task_text="Найдите 3/4 от числа 60.",
        expected_answer="45",
        profile=profile,
        all_variants=all_variants,
        target_idx=1,
        fixture_id="m01",
    )

    assert result.variant.idx == 1
    assert result.variant.text
    assert result.variant.answer
    assert result.decision.variant_idx == 1
    assert result.decision.decision in ("keep", "warn", "repair", "needs_review")
    assert result.structural is not None
    assert result.difficulty is not None
    assert result.semantic is not None
