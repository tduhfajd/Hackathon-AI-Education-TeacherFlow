"""Pipeline orchestrator — analyzer → generator → judges → voting → repair.

Wires the full end-to-end generation pipeline with speed optimizations
(see ``docs/pipeline-speed-optimization-plan.md``):

- P1-A: cached reference profile on ``tasks.analyzed_json``
- P1-B: surgical repair via ``generate_single`` per failed idx
- P1-C: deterministic cheap gates + conditional LLM judges
- P2: per-variant profiles from generator output (no N× analyze)
- P4-A: template path for numbers-only fraction tasks
- P4-C: ``quality_mode`` fast (gates only) vs full
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

from apps.api.llm.metrics import get_llm_metrics, reset_llm_metrics
from apps.api.pipeline.analyzer import analyze, analyze_reference
from apps.api.pipeline.profile_distance import (
    apply_profile_distance_gate,
    compute_profile_distance,
    policy_document_for_subject,
    profiles_for_variants,
)
from apps.api.pipeline.generator import format_repair_notes, generate, generate_single
from apps.api.pipeline.judge_runner import (
    JudgeSources,
    QualityMode,
    run_judges,
    run_judges_incremental,
)
from apps.api.pipeline.judges import (
    difficulty_judge,
    semantic_judge,
    structural_judge,
)
from apps.api.pipeline.semantic_preferences import apply_semantic_preferences
from apps.api.pipeline.schemas import (
    AnalyzerOutput,
    DifficultyJudgeOutput,
    GeneratedVariant,
    GeneratorOutput,
    SemanticJudgeOutput,
    StructuralJudgeOutput,
    VotingDecision,
)
from apps.api.pipeline.template_numbers import try_template_generate
from apps.api.pipeline.voting import vote_on_variant
from apps.api.policies import resolve_policy_for_subject

MAX_REPAIR_RETRIES = 4

StepCallback = Callable[[str], None]
VariantsDraftCallback = Callable[[GeneratorOutput, AnalyzerOutput], None]


@dataclass
class PipelineResult:
    """End-to-end output of run_pipeline: profile + variants + per-variant verdicts."""

    profile: AnalyzerOutput
    variants: GeneratorOutput
    decisions: list[VotingDecision]
    structural_results: list[StructuralJudgeOutput]
    difficulty_results: list[DifficultyJudgeOutput]
    semantic_result: SemanticJudgeOutput
    repair_attempts: int
    variant_profiles: dict[int, AnalyzerOutput] = field(default_factory=dict)
    llm_calls_total: int = 0
    llm_calls_skipped: int = 0
    llm_tokens_total: int = 0
    analyze_cache_hit: bool = False
    generation_path: Literal["llm", "template_numbers"] = "llm"
    judge_sources: JudgeSources | None = None

    @property
    def pass_rate(self) -> float:
        if not self.decisions:
            return 0.0
        accepted = sum(1 for d in self.decisions if d.decision in ("keep", "warn"))
        return accepted / len(self.decisions)


def run_pipeline(
    *,
    task_text: str,
    expected_answer: str,
    n_variants: int,
    fixture_id: str,
    request_id: str | None = None,
    variation_types: list[str] | None = None,
    locked_fragments: list[str] | None = None,
    number_range: dict | None = None,
    cached_profile: dict | None = None,
    task_subject: str | None = None,
    grade_level: int | None = None,
    course_slug: str | None = None,
    quality_mode: QualityMode = "full",
    require_unique_answers: bool = True,
    on_step: StepCallback | None = None,
    on_variants_draft: VariantsDraftCallback | None = None,
) -> PipelineResult:
    """Run analyzer → generator → judges → voting with optional cache and fast mode."""
    def _step(name: str) -> None:
        if on_step is not None:
            on_step(name)

    reset_llm_metrics()

    _step("analyze")
    profile, cache_hit = analyze_reference(
        task_text=task_text,
        fixture_id=fixture_id,
        cached_profile=cached_profile,
        request_id=request_id,
        task_subject=task_subject,
        grade_level=grade_level,
        course_slug=course_slug,
    )

    _step("generate")
    generation_path: Literal["llm", "template_numbers"] = "llm"
    variants = try_template_generate(
        task_text=task_text,
        profile=profile,
        n_variants=n_variants,
        variation_types=variation_types,
    )
    if variants is None:
        variants = generate(
            task_text=task_text,
            expected_answer=expected_answer,
            profile=profile,
            n_variants=n_variants,
            fixture_id=fixture_id,
            request_id=request_id,
            variation_types=variation_types,
            locked_fragments=locked_fragments,
            number_range=number_range,
        )
    else:
        generation_path = "template_numbers"

    if on_variants_draft is not None:
        on_variants_draft(variants, profile)
    _step("variants_draft")

    repair_attempts = 0
    structural_results: list[StructuralJudgeOutput] | None = None
    difficulty_results: list[DifficultyJudgeOutput] | None = None
    semantic_result: SemanticJudgeOutput | None = None
    judge_sources: JudgeSources | None = None
    last_changed_idxs: set[int] | None = None
    final_variant_profiles: dict[int, AnalyzerOutput] = {}

    while True:
        _step("judge")
        policy_doc = policy_document_for_subject(
            profile.subject,
            course_slug=profile.course_slug,
            method_family=profile.method_family,
        )
        if structural_results is None:
            structural_results, difficulty_results, semantic_result, _gates, judge_sources = (
                run_judges(
                    profile=profile,
                    reference_text=task_text,
                    variants=variants,
                    fixture_id=fixture_id,
                    request_id=request_id,
                    policy=policy_doc,
                    quality_mode=quality_mode,
                    locked_fragments=locked_fragments,
                )
            )
            semantic_result = apply_semantic_preferences(
                semantic_result,
                require_unique_answers=require_unique_answers,
            )
        else:
            assert last_changed_idxs is not None
            assert difficulty_results is not None
            assert semantic_result is not None
            structural_results, difficulty_results, semantic_result, _gates, judge_sources = (
                run_judges_incremental(
                    profile=profile,
                    reference_text=task_text,
                    variants=variants,
                    fixture_id=fixture_id,
                    request_id=request_id,
                    policy=policy_doc,
                    quality_mode=quality_mode,
                    changed_idxs=last_changed_idxs,
                    prior_structural=structural_results,
                    prior_difficulty=difficulty_results,
                    prior_sources=judge_sources,
                    locked_fragments=locked_fragments,
                )
            )
            semantic_result = apply_semantic_preferences(
                semantic_result,
                require_unique_answers=require_unique_answers,
            )

        is_repair_attempt = repair_attempts >= MAX_REPAIR_RETRIES
        _step("profile_check")
        variant_profiles = profiles_for_variants(
            reference=profile,
            variants=variants,
            fixture_id=fixture_id,
            request_id=request_id,
            reference_text=task_text,
        )
        final_variant_profiles = variant_profiles
        decisions: list[VotingDecision] = []
        for v in variants.variants:
            distance = compute_profile_distance(
                reference=profile,
                variant=variant_profiles[v.idx],
                policy=policy_doc,
                reference_text=task_text,
            )
            voted = vote_on_variant(
                variant_idx=v.idx,
                structural=structural_results[v.idx],
                difficulty=difficulty_results[v.idx],
                semantic=semantic_result,
                is_repair_attempt=is_repair_attempt,
            )
            decisions.append(
                apply_profile_distance_gate(
                    voted,
                    distance,
                    is_repair_attempt=is_repair_attempt,
                )
            )

        needs_repair = any(d.decision == "repair" for d in decisions)
        if not needs_repair or is_repair_attempt:
            break

        repair_attempts += 1
        _step("repair")
        variants, last_changed_idxs = _surgical_repair(
            task_text=task_text,
            expected_answer=expected_answer,
            profile=profile,
            variants=variants,
            decisions=decisions,
            semantic_result=semantic_result,
            fixture_id=fixture_id,
            request_id=request_id,
            variation_types=variation_types,
            locked_fragments=locked_fragments,
            number_range=number_range,
        )

    metrics = get_llm_metrics()
    return PipelineResult(
        profile=profile,
        variants=variants,
        decisions=decisions,
        structural_results=structural_results,
        difficulty_results=difficulty_results,
        semantic_result=semantic_result,
        repair_attempts=repair_attempts,
        variant_profiles=final_variant_profiles,
        llm_calls_total=metrics.calls_total,
        llm_calls_skipped=metrics.calls_skipped,
        llm_tokens_total=metrics.tokens_total,
        analyze_cache_hit=cache_hit,
        generation_path=generation_path,
        judge_sources=judge_sources,
    )


def _semantic_repair_cluster(
    semantic_result: SemanticJudgeOutput,
    repair_idxs: set[int],
) -> set[int]:
    """Expand repair set to every variant in a semantic pair that touches a repair idx."""
    cluster = set(repair_idxs)
    for pair in semantic_result.trivial_copies + semantic_result.duplicate_pairs:
        ids = set(pair)
        if ids & repair_idxs:
            cluster |= ids
    for collision in semantic_result.answer_collisions:
        ids = set(collision.ids)
        if ids & repair_idxs:
            cluster |= ids
    return cluster


def _surgical_repair(
    *,
    task_text: str,
    expected_answer: str,
    profile: AnalyzerOutput,
    variants: GeneratorOutput,
    decisions: list[VotingDecision],
    semantic_result: SemanticJudgeOutput,
    fixture_id: str,
    request_id: str | None,
    variation_types: list[str] | None,
    locked_fragments: list[str] | None = None,
    number_range: dict | None = None,
) -> tuple[GeneratorOutput, set[int]]:
    """Regenerate variants flagged ``repair`` (plan P1-B).

    When semantic reports trivial copies or near-duplicates across a pair,
    regenerate the full variant set so new texts are mutually consistent.
    Per-variant ``generate_single`` cannot break a pairwise collision alone.

    Returns ``(variants, changed_idxs)`` for incremental re-judge.
    """
    repair_idxs = {d.variant_idx for d in decisions if d.decision == "repair"}
    if not repair_idxs:
        return variants, set()

    repair_decisions = [d for d in decisions if d.decision == "repair"]
    notes = format_repair_notes(repair_decisions, variants)
    cluster = _semantic_repair_cluster(semantic_result, repair_idxs)
    set_level_uniqueness = bool(
        semantic_result.trivial_copies
        or semantic_result.duplicate_pairs
        or semantic_result.answer_collisions
    )
    if semantic_result.answer_collisions:
        collision_lines = [
            "Каждый вариант должен иметь **уникальный** численный/текстовый ответ.",
            "Запрещённые повторы из прошлого набора:",
        ]
        for collision in semantic_result.answer_collisions:
            collision_lines.append(
                f"- ответ {collision.answer!r} у вариантов {sorted(collision.ids)} — "
                "не используй этот ответ в других вариантах"
            )
        notes = notes + "\n\n" + "\n".join(collision_lines)
    if len(cluster) >= 2 and set_level_uniqueness:
        out = generate(
            task_text=task_text,
            expected_answer=expected_answer,
            profile=profile,
            n_variants=len(variants.variants),
            fixture_id=fixture_id,
            request_id=request_id,
            repair_notes=notes,
            variation_types=variation_types,
            locked_fragments=locked_fragments,
            number_range=number_range,
        )
        return out, {v.idx for v in out.variants}

    by_idx = {v.idx: v for v in variants.variants}
    for idx in sorted(repair_idxs):
        by_idx[idx] = generate_single(
            task_text=task_text,
            expected_answer=expected_answer,
            profile=profile,
            variant_idx=idx,
            fixture_id=fixture_id,
            request_id=request_id,
            repair_notes=notes,
            variation_types=variation_types,
            locked_fragments=locked_fragments,
            number_range=number_range,
        )

    ordered = [by_idx[i] for i in sorted(by_idx)]
    return GeneratorOutput(variants=ordered), set(repair_idxs)


@dataclass
class SingleRegenerateResult:
    variant: GeneratedVariant
    structural: StructuralJudgeOutput
    difficulty: DifficultyJudgeOutput
    semantic: SemanticJudgeOutput
    decision: VotingDecision


def run_single_regenerate(
    *,
    task_text: str,
    expected_answer: str,
    profile: AnalyzerOutput,
    all_variants: GeneratorOutput,
    target_idx: int,
    fixture_id: str,
    request_id: str | None = None,
    variation_types: list[str] | None = None,
    locked_fragments: list[str] | None = None,
    number_range: dict | None = None,
    on_step: StepCallback | None = None,
) -> SingleRegenerateResult:
    """Regenerate one variant and re-run judges on the updated set."""
    def _step(name: str) -> None:
        if on_step is not None:
            on_step(name)

    reset_llm_metrics()

    _step("generate")
    new_variant = generate_single(
        task_text=task_text,
        expected_answer=expected_answer,
        profile=profile,
        variant_idx=target_idx,
        fixture_id=fixture_id,
        request_id=request_id,
        variation_types=variation_types,
        locked_fragments=locked_fragments,
        number_range=number_range,
    )

    updated_variants = [
        new_variant if v.idx == target_idx else v
        for v in all_variants.variants
    ]
    synthetic_set = GeneratorOutput(variants=updated_variants)

    _step("judge")
    struct = structural_judge(
        analyzer_output=profile,
        variant_text=new_variant.text,
        fixture_id=fixture_id,
        variant_idx=target_idx,
        request_id=request_id,
    )
    diff = difficulty_judge(
        reference_text=task_text,
        variant_text=new_variant.text,
        reference_profile=profile,
        fixture_id=fixture_id,
        variant_idx=target_idx,
        request_id=request_id,
        policy=resolve_policy_for_subject(
            profile.subject,
            course_slug=profile.course_slug,
            method_family=profile.method_family,
        ),
    )
    sem = semantic_judge(
        reference_text=task_text,
        variants=synthetic_set,
        fixture_id=fixture_id,
        request_id=request_id,
    )

    _step("profile_check")
    if new_variant.profile is not None:
        variant_profile = new_variant.profile.to_analyzer_output(profile.subject)
    else:
        variant_profile = analyze(
            task_text=new_variant.text,
            fixture_id=fixture_id,
            request_id=request_id,
        )
    distance = compute_profile_distance(
        reference=profile,
        variant=variant_profile,
        policy=policy_document_for_subject(
            profile.subject,
            course_slug=profile.course_slug,
            method_family=profile.method_family,
        ),
        reference_text=task_text,
    )
    decision = apply_profile_distance_gate(
        vote_on_variant(
            variant_idx=target_idx,
            structural=struct,
            difficulty=diff,
            semantic=sem,
            is_repair_attempt=False,
        ),
        distance,
        is_repair_attempt=False,
    )

    return SingleRegenerateResult(
        variant=new_variant,
        structural=struct,
        difficulty=diff,
        semantic=sem,
        decision=decision,
    )
