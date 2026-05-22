"""Pipeline orchestrator — analyzer → generator → 3 judges → voting → repair.

Day 3 PR #16. Wires the full end-to-end generation pipeline. Plan §1.4 +
§4. This is the inner-loop entry point for `make goldset` and for the
spike notebook; the HTTP layer (Day 4+) wraps this in an asyncio.Task.

Pipeline phases:
  1. Analyzer       — extract difficulty profile + invariants from reference
  2. Generator      — produce N variants of the reference task
  3. Three judges   — structural (per variant) + difficulty (per variant)
                      + semantic (set-level)
  4. Voting         — combine judge verdicts per variant
  5. Repair loop    — for variants flagged `repair`, regen up to MAX_RETRIES
                      times with judge feedback in the prompt
  6. Final assembly — return list of (variant, decision) pairs

Retry budget is per-variant_set (4 total), not per-variant (would explode
at N=10). See CLAUDE.md §5.

Repair re-runs the generator with ``repair_notes`` from failed judge/profile
checks. Retries also absorb LLM nondeterminism when feedback alone is not enough.
"""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from apps.api.config import get_settings
from apps.api.policies import resolve_policy_for_subject
from apps.api.pipeline.analyzer import analyze
from apps.api.pipeline.profile_distance import (
    analyze_variant_profiles,
    apply_profile_distance_gate,
    compute_profile_distance,
    policy_document_for_subject,
)
from apps.api.pipeline.generator import format_repair_notes, generate, generate_single
from apps.api.pipeline.judges import (
    difficulty_judge,
    semantic_judge,
    structural_judge,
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

# Per CLAUDE.md §5: 4 retries per variant_set total (NOT per variant).
MAX_REPAIR_RETRIES = 4

StepCallback = Callable[[str], None]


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

    @property
    def pass_rate(self) -> float:
        """Fraction of variants with decision in {keep, warn}."""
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
    on_step: StepCallback | None = None,
) -> PipelineResult:
    """Run the full analyzer → generator → judges → voting pipeline.

    `fixture_id` selects the goldset entry whose fake/recorded cassettes
    are replayed when LLM_BACKEND is fake or recorded. For gigachat
    gigachat, fixture_id only affects cassette key naming.

    If any variant is flagged `repair`, the orchestrator re-runs the generator
    with ``repair_notes`` built from judge and profile-distance reasons.
    """
    def _step(name: str) -> None:
        if on_step is not None:
            on_step(name)

    _step("analyze")
    profile = analyze(
        task_text=task_text, fixture_id=fixture_id, request_id=request_id
    )

    _step("generate")
    variants = generate(
        task_text=task_text,
        expected_answer=expected_answer,
        profile=profile,
        n_variants=n_variants,
        fixture_id=fixture_id,
        request_id=request_id,
        variation_types=variation_types,
    )

    repair_attempts = 0
    while True:
        _step("judge")
        structural_results, difficulty_results, semantic_result = _judge_all(
            profile=profile,
            reference_text=task_text,
            variants=variants,
            fixture_id=fixture_id,
            request_id=request_id,
        )

        is_repair_attempt = repair_attempts >= MAX_REPAIR_RETRIES
        _step("profile_check")
        variant_profiles = analyze_variant_profiles(
            variants=variants,
            fixture_id=fixture_id,
            request_id=request_id,
        )
        policy_doc = policy_document_for_subject(profile.subject)
        decisions = []
        for v in variants.variants:
            distance = compute_profile_distance(
                reference=profile,
                variant=variant_profiles[v.idx],
                policy=policy_doc,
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
        variants = generate(
            task_text=task_text,
            expected_answer=expected_answer,
            profile=profile,
            n_variants=n_variants,
            fixture_id=fixture_id,
            request_id=request_id,
            repair_notes=format_repair_notes(decisions, variants),
            variation_types=variation_types,
        )

    return PipelineResult(
        profile=profile,
        variants=variants,
        decisions=decisions,
        structural_results=structural_results,
        difficulty_results=difficulty_results,
        semantic_result=semantic_result,
        repair_attempts=repair_attempts,
    )


def _judge_all(
    *,
    profile: AnalyzerOutput,
    reference_text: str,
    variants: GeneratorOutput,
    fixture_id: str,
    request_id: str | None,
) -> tuple[
    list[StructuralJudgeOutput],
    list[DifficultyJudgeOutput],
    SemanticJudgeOutput,
]:
    """Run all three judges with bounded parallelism.

    Structural and difficulty checks are independent per variant. Running
    them serially makes N=7 perform 15 judge calls one-by-one; bounded fan-out
    keeps latency tolerable without stampeding GigaChat.
    """
    variant_list = variants.variants
    policy = resolve_policy_for_subject(profile.subject)
    max_idx = max((v.idx for v in variant_list), default=-1)
    structural_results: list[StructuralJudgeOutput | None] = [None] * (max_idx + 1)
    difficulty_results: list[DifficultyJudgeOutput | None] = [None] * (max_idx + 1)
    max_workers = max(1, min(get_settings().judge_parallelism, len(variant_list) * 2 + 1))

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        structural_futures = {
            v.idx: executor.submit(
                structural_judge,
                analyzer_output=profile,
                variant_text=v.text,
                fixture_id=fixture_id,
                variant_idx=v.idx,
                request_id=request_id,
            )
            for v in variant_list
        }
        difficulty_futures = {
            v.idx: executor.submit(
                difficulty_judge,
                reference_text=reference_text,
                variant_text=v.text,
                reference_profile=profile,
                fixture_id=fixture_id,
                variant_idx=v.idx,
                request_id=request_id,
                policy=policy,
            )
            for v in variant_list
        }
        semantic_future = executor.submit(
            semantic_judge,
            reference_text=reference_text,
            variants=variants,
            fixture_id=fixture_id,
            request_id=request_id,
        )

        for idx, future in structural_futures.items():
            structural_results[idx] = future.result()
        for idx, future in difficulty_futures.items():
            difficulty_results[idx] = future.result()
        semantic_result = semantic_future.result()

    structural = [r for r in structural_results if r is not None]
    difficulty = [r for r in difficulty_results if r is not None]
    if len(structural) != len(variant_list) or len(difficulty) != len(variant_list):
        raise RuntimeError("judge result count mismatch")
    return structural, difficulty, semantic_result


@dataclass
class SingleRegenerateResult:
    """Output of run_single_regenerate: one new variant + its verdicts."""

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
    on_step: StepCallback | None = None,
) -> SingleRegenerateResult:
    """Regenerate one variant and re-run judges on it.

    `all_variants` is the full current set (needed for the semantic judge
    which checks answer collisions across variants). The variant at
    `target_idx` is replaced with the newly generated one before the
    semantic judge runs.
    """
    def _step(name: str) -> None:
        if on_step is not None:
            on_step(name)

    _step("generate")
    new_variant = generate_single(
        task_text=task_text,
        expected_answer=expected_answer,
        profile=profile,
        variant_idx=target_idx,
        fixture_id=fixture_id,
        request_id=request_id,
    )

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
        policy=resolve_policy_for_subject(profile.subject),
    )

    # Rebuild the full set with the regenerated variant for the semantic judge.
    updated_variants = [
        new_variant if v.idx == target_idx else v
        for v in all_variants.variants
    ]
    synthetic_set = GeneratorOutput(variants=updated_variants)

    sem = semantic_judge(
        reference_text=task_text,
        variants=synthetic_set,
        fixture_id=fixture_id,
        request_id=request_id,
    )

    _step("profile_check")
    variant_profile = analyze(
        task_text=new_variant.text,
        fixture_id=fixture_id,
        request_id=request_id,
    )
    distance = compute_profile_distance(
        reference=profile,
        variant=variant_profile,
        policy=policy_document_for_subject(profile.subject),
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
