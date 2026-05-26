"""Orchestrator tests — end-to-end pipeline wiring.

Day 3 PR #16. Covers:
  - Happy path on m01 with fake backend → 3 keep + pass_rate 1.0
  - Repair loop triggers when a judge fails on first attempt
  - needs_review when retries exhausted but variants still fail
"""

from __future__ import annotations

import pytest

from apps.api.pipeline import judge_runner, orchestrator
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
    monkeypatch.setenv("JUDGE_BATCH_MODE", "0")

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

    from apps.api.pipeline.cheap_gates import CheapGateReport, GateVerdict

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
    monkeypatch.setattr(judge_runner, "structural_judge", fail_structural)
    monkeypatch.setattr(judge_runner, "difficulty_judge", fail_difficulty)

    generate_calls: list[dict[str, object]] = []
    single_calls: list[dict[str, object]] = []
    real_generate = orchestrator.generate
    real_single = orchestrator.generate_single

    def spy_generate(**kwargs: object) -> GeneratorOutput:
        generate_calls.append(kwargs)
        return real_generate(**kwargs)  # type: ignore[arg-type]

    def spy_single(**kwargs: object) -> GeneratedVariant:
        single_calls.append(kwargs)
        return real_single(**kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(orchestrator, "generate", spy_generate)
    monkeypatch.setattr(orchestrator, "generate_single", spy_single)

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
    assert len(generate_calls) == 1
    assert generate_calls[0].get("repair_notes") is None
    assert len(single_calls) == 3 * MAX_REPAIR_RETRIES
    for retry_call in single_calls:
        notes = retry_call.get("repair_notes")
        assert isinstance(notes, str)
        assert "Вариант" in notes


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

    monkeypatch.setattr(orchestrator, "profiles_for_variants", _drifted_profiles)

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
def test_analyze_cache_skips_llm_when_valid_profile(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LLM_BACKEND", "fake")
    cached = AnalyzerOutput(
        subject="math",
        steps=2,
        operations=["умножение", "деление"],
        bloom_level="apply",
        lexical_complexity="A2",
        answer_form="число",
        invariants=["задача на дроби"],
        numeric_range_class="int_0_100",
        solution_uniqueness="unique",
    ).model_dump()
    result = run_pipeline(
        task_text="Найдите 3/4 от числа 60.",
        expected_answer="45",
        n_variants=3,
        fixture_id="m01",
        cached_profile=cached,
    )
    assert result.analyze_cache_hit is True


@pytest.mark.fast
def test_fast_quality_mode_skips_llm_judges(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_BACKEND", "fake")
    from apps.api.llm import metrics as llm_metrics

    llm_metrics.reset_llm_metrics()
    result = run_pipeline(
        task_text="Найдите 3/4 от числа 60.",
        expected_answer="45",
        n_variants=3,
        fixture_id="m01",
        quality_mode="fast",
    )
    m = llm_metrics.get_llm_metrics()
    assert m.calls_skipped >= 3
    assert result.llm_calls_total <= 3
    assert result.llm_tokens_total == m.tokens_total


@pytest.mark.fast
def test_template_path_for_numbers_only(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_BACKEND", "fake")
    result = run_pipeline(
        task_text="Найдите 3/4 от числа 60.",
        expected_answer="45",
        n_variants=3,
        fixture_id="m01",
        variation_types=["numbers"],
        quality_mode="fast",
    )
    assert result.generation_path == "template_numbers"
    assert len(result.variants.variants) == 3


@pytest.mark.fast
def test_incremental_rejudge_only_changed_variants(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """After surgical repair of one idx, structural/difficulty judges run once (plan P1-B)."""
    from apps.api.pipeline.schemas import VotingDecision

    monkeypatch.setenv("LLM_BACKEND", "fake")
    monkeypatch.setenv("JUDGE_BATCH_MODE", "0")

    calls: dict[str, list[int]] = {"structural": [], "difficulty": []}
    real_structural = judge_runner.structural_judge
    real_vote = orchestrator.vote_on_variant

    def track_structural(*, variant_idx: int, **_kwargs: object) -> StructuralJudgeOutput:
        calls["structural"].append(variant_idx)
        return real_structural(variant_idx=variant_idx, **_kwargs)  # type: ignore[arg-type]

    vote_pass = {"n": 0}

    def vote_repair_idx1_once(**kwargs: object) -> VotingDecision:
        if vote_pass["n"] == 0 and kwargs.get("variant_idx") == 1:
            vote_pass["n"] += 1
            return VotingDecision(
                variant_idx=1,
                decision="repair",
                pass_count=1,
                reasons=["forced repair for test"],
            )
        return real_vote(**kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(judge_runner, "structural_judge", track_structural)
    monkeypatch.setattr(orchestrator, "vote_on_variant", vote_repair_idx1_once)

    result = run_pipeline(
        task_text="Найдите 3/4 от числа 60.",
        expected_answer="45",
        n_variants=3,
        fixture_id="m01",
    )

    assert result.repair_attempts == 1
    assert calls["structural"].count(1) == 2  # initial + incremental repair pass
    assert calls["structural"].count(0) == 1
    assert calls["structural"].count(2) == 1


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
