"""Judge orchestration with cheap gates and optional LLM skip (plan P1-C, P3)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Literal

from apps.api.config import get_settings
from apps.api.llm.metrics import record_llm_skipped
from apps.api.pipeline.cheap_gates import (
    CheapGateReport,
    apply_locked_fragments_structural_overlay,
    apply_numbered_structural_overlay,
    run_cheap_gates,
)
from apps.api.pipeline.judges import (
    difficulty_batch_judge,
    difficulty_judge,
    semantic_judge,
    structural_batch_judge,
    structural_judge,
)
from apps.api.pipeline.schemas import (
    AnalyzerOutput,
    DifficultyJudgeOutput,
    GeneratorOutput,
    SemanticJudgeOutput,
    StructuralJudgeOutput,
)
from apps.api.policies.loader import PolicyDocument

QualityMode = Literal["fast", "full"]
JudgeSource = Literal["llm", "deterministic"]


@dataclass(frozen=True)
class JudgeSources:
    """Per-judge provenance for UI and debugging (plan P1-C)."""

    structural: tuple[JudgeSource, ...]
    difficulty: tuple[JudgeSource, ...]
    semantic: JudgeSource

    def for_variant(self, idx: int) -> dict[str, JudgeSource]:
        return {
            "structural": self.structural[idx],
            "difficulty": self.difficulty[idx],
            "semantic": self.semantic,
        }


def _synthetic_structural(reason: str) -> StructuralJudgeOutput:
    return StructuralJudgeOutput(
        pass_=True,
        missing_invariants=[],
        extras=[],
        score=10,
        reasoning=reason,
    )


def _synthetic_difficulty(reason: str) -> DifficultyJudgeOutput:
    return DifficultyJudgeOutput(
        delta_estimate=0,
        pass_=True,
        score=10,
        reasoning=reason,
    )


def judge_batch_mode_enabled() -> bool:
    """Plan P3-A: 2 batch Lite calls instead of 2N per-variant judges."""
    raw = os.environ.get("JUDGE_BATCH_MODE")
    if raw is not None:
        return raw.strip().lower() in ("1", "true", "yes")
    return get_settings().judge_batch_mode


def _synthetic_semantic(reason: str) -> SemanticJudgeOutput:
    return SemanticJudgeOutput(
        pass_=True,
        duplicate_pairs=[],
        answer_collisions=[],
        trivial_copies=[],
        score=10,
        reasoning=reason,
    )


def run_judges(
    *,
    profile: AnalyzerOutput,
    reference_text: str,
    variants: GeneratorOutput,
    fixture_id: str,
    request_id: str | None,
    policy: PolicyDocument,
    quality_mode: QualityMode = "full",
    gates: CheapGateReport | None = None,
    locked_fragments: list[str] | None = None,
) -> tuple[
    list[StructuralJudgeOutput],
    list[DifficultyJudgeOutput],
    SemanticJudgeOutput,
    CheapGateReport,
    JudgeSources,
]:
    """Run cheap gates then LLM judges where still needed."""
    gate_report = gates or run_cheap_gates(
        profile=profile,
        variants=variants,
        reference_text=reference_text,
        locked_fragments=locked_fragments,
    )
    variant_list = variants.variants
    max_idx = max((v.idx for v in variant_list), default=-1)
    structural: list[StructuralJudgeOutput | None] = [None] * (max_idx + 1)
    difficulty: list[DifficultyJudgeOutput | None] = [None] * (max_idx + 1)
    struct_src: list[JudgeSource | None] = [None] * (max_idx + 1)
    diff_src: list[JudgeSource | None] = [None] * (max_idx + 1)

    fast = quality_mode == "fast"
    skip_structural_llm = fast or not gate_report.needs_structural_llm()
    skip_difficulty_llm = fast or not gate_report.needs_difficulty_llm(subject=profile.subject)
    skip_semantic_llm = fast or not gate_report.needs_semantic_llm()
    if (
        not fast
        and profile.steps == 1
        and profile.answer_form in {"открытый", "текст"}
        and gate_report.answer_collisions.passed
        and gate_report.text_near_duplicates.passed
    ):
        # Open single-step: shared lemma (genre/topic) and batch judges over-flag.
        skip_semantic_llm = True
        skip_structural_llm = True
        skip_difficulty_llm = True
    if (
        not fast
        and profile.steps == 1
        and profile.answer_form == "выбор"
        and profile.subject not in ("math", "english")
        and gate_report.numbered_item_count.passed
    ):
        skip_structural_llm = True
        skip_difficulty_llm = True
    if (
        not fast
        and profile.subject == "informatics"
        and profile.steps <= 2
        and profile.answer_form == "число"
        and gate_report.answer_collisions.passed
        and gate_report.numbered_item_count.passed
    ):
        skip_structural_llm = True
        skip_difficulty_llm = True

    det_reason = "детерминированная пред-проверка"
    use_batch = judge_batch_mode_enabled() and not fast

    if use_batch:
        if skip_structural_llm:
            for v in variant_list:
                structural[v.idx] = _synthetic_structural(det_reason)
                struct_src[v.idx] = "deterministic"
                record_llm_skipped(1)
        else:
            struct_list = structural_batch_judge(
                analyzer_output=profile,
                variants=variants,
                fixture_id=fixture_id,
                request_id=request_id,
            )
            for v, verdict in zip(variant_list, struct_list, strict=True):
                structural[v.idx] = verdict
                struct_src[v.idx] = "llm"

        if skip_difficulty_llm:
            for v in variant_list:
                difficulty[v.idx] = _synthetic_difficulty(det_reason)
                diff_src[v.idx] = "deterministic"
                record_llm_skipped(1)
        else:
            diff_list = difficulty_batch_judge(
                reference_text=reference_text,
                reference_profile=profile,
                variants=variants,
                fixture_id=fixture_id,
                request_id=request_id,
                policy=policy,
            )
            for v, verdict in zip(variant_list, diff_list, strict=True):
                difficulty[v.idx] = verdict
                diff_src[v.idx] = "llm"
    else:
        for v in variant_list:
            if skip_structural_llm:
                structural[v.idx] = _synthetic_structural(det_reason)
                struct_src[v.idx] = "deterministic"
                record_llm_skipped(1)
            else:
                struct_src[v.idx] = "llm"
                structural[v.idx] = structural_judge(
                    analyzer_output=profile,
                    variant_text=v.text,
                    fixture_id=fixture_id,
                    variant_idx=v.idx,
                    request_id=request_id,
                )

            if skip_difficulty_llm:
                difficulty[v.idx] = _synthetic_difficulty(det_reason)
                diff_src[v.idx] = "deterministic"
                record_llm_skipped(1)
            else:
                diff_src[v.idx] = "llm"
                difficulty[v.idx] = difficulty_judge(
                    reference_text=reference_text,
                    variant_text=v.text,
                    reference_profile=profile,
                    fixture_id=fixture_id,
                    variant_idx=v.idx,
                    request_id=request_id,
                    policy=policy,
                )

    if skip_semantic_llm:
        semantic = _synthetic_semantic(det_reason)
        sem_src: JudgeSource = "deterministic"
        record_llm_skipped(1)
    else:
        sem_src = "llm"
        semantic = semantic_judge(
            reference_text=reference_text,
            variants=variants,
            fixture_id=fixture_id,
            request_id=request_id,
        )

    struct_out = [r for r in structural if r is not None]
    diff_out = [r for r in difficulty if r is not None]
    if len(struct_out) != len(variant_list) or len(diff_out) != len(variant_list):
        raise RuntimeError("judge result count mismatch")
    struct_out = apply_numbered_structural_overlay(
        reference_text=reference_text,
        variants=variants,
        structural=struct_out,
    )
    struct_out = apply_locked_fragments_structural_overlay(
        variants=variants,
        structural=struct_out,
        locked_fragments=locked_fragments,
    )
    sources = JudgeSources(
        structural=tuple(s if s is not None else "llm" for s in struct_src),
        difficulty=tuple(d if d is not None else "llm" for d in diff_src),
        semantic=sem_src,
    )
    return struct_out, diff_out, semantic, gate_report, sources


def run_judges_incremental(
    *,
    profile: AnalyzerOutput,
    reference_text: str,
    variants: GeneratorOutput,
    fixture_id: str,
    request_id: str | None,
    policy: PolicyDocument,
    quality_mode: QualityMode,
    changed_idxs: set[int],
    prior_structural: list[StructuralJudgeOutput],
    prior_difficulty: list[DifficultyJudgeOutput],
    prior_sources: JudgeSources | None = None,
    locked_fragments: list[str] | None = None,
) -> tuple[
    list[StructuralJudgeOutput],
    list[DifficultyJudgeOutput],
    SemanticJudgeOutput,
    CheapGateReport,
    JudgeSources,
]:
    """Re-run judges only for ``changed_idxs``; always refresh semantic (plan P1-B)."""
    gate_report = run_cheap_gates(
        profile=profile,
        variants=variants,
        reference_text=reference_text,
        locked_fragments=locked_fragments,
    )
    variant_list = variants.variants
    max_idx = max((v.idx for v in variant_list), default=-1)
    structural: list[StructuralJudgeOutput | None] = list(prior_structural)
    difficulty: list[DifficultyJudgeOutput | None] = list(prior_difficulty)
    struct_src: list[JudgeSource | None] = (
        list(prior_sources.structural) if prior_sources else [None] * (max_idx + 1)
    )
    diff_src: list[JudgeSource | None] = (
        list(prior_sources.difficulty) if prior_sources else [None] * (max_idx + 1)
    )

    fast = quality_mode == "fast"
    skip_structural_llm = fast or not gate_report.needs_structural_llm()
    skip_difficulty_llm = fast or not gate_report.needs_difficulty_llm(subject=profile.subject)
    skip_semantic_llm = fast or not gate_report.needs_semantic_llm()
    if (
        not fast
        and profile.steps == 1
        and profile.answer_form in {"открытый", "текст"}
        and gate_report.answer_collisions.passed
        and gate_report.text_near_duplicates.passed
    ):
        skip_semantic_llm = True
        skip_structural_llm = True
        skip_difficulty_llm = True
    if (
        not fast
        and profile.steps == 1
        and profile.answer_form == "выбор"
        and profile.subject not in ("math", "english")
        and gate_report.numbered_item_count.passed
    ):
        skip_structural_llm = True
        skip_difficulty_llm = True
    if (
        not fast
        and profile.subject == "informatics"
        and profile.steps <= 2
        and profile.answer_form == "число"
        and gate_report.answer_collisions.passed
        and gate_report.numbered_item_count.passed
    ):
        skip_structural_llm = True
        skip_difficulty_llm = True
    det_reason = "детерминированная пред-проверка"

    by_idx = {v.idx: v for v in variant_list}
    for idx in sorted(changed_idxs):
        v = by_idx[idx]
        if skip_structural_llm:
            structural[idx] = _synthetic_structural(det_reason)
            struct_src[idx] = "deterministic"
            record_llm_skipped(1)
        else:
            struct_src[idx] = "llm"
            structural[idx] = structural_judge(
                analyzer_output=profile,
                variant_text=v.text,
                fixture_id=fixture_id,
                variant_idx=idx,
                request_id=request_id,
            )

        if skip_difficulty_llm:
            difficulty[idx] = _synthetic_difficulty(det_reason)
            diff_src[idx] = "deterministic"
            record_llm_skipped(1)
        else:
            diff_src[idx] = "llm"
            difficulty[idx] = difficulty_judge(
                reference_text=reference_text,
                variant_text=v.text,
                reference_profile=profile,
                fixture_id=fixture_id,
                variant_idx=idx,
                request_id=request_id,
                policy=policy,
            )

    if skip_semantic_llm:
        semantic = _synthetic_semantic(det_reason)
        sem_src: JudgeSource = "deterministic"
        record_llm_skipped(1)
    else:
        sem_src = "llm"
        semantic = semantic_judge(
            reference_text=reference_text,
            variants=variants,
            fixture_id=fixture_id,
            request_id=request_id,
        )

    struct_out = [r for r in structural if r is not None]
    diff_out = [r for r in difficulty if r is not None]
    if len(struct_out) != len(variant_list) or len(diff_out) != len(variant_list):
        raise RuntimeError("incremental judge result count mismatch")
    struct_out = apply_numbered_structural_overlay(
        reference_text=reference_text,
        variants=variants,
        structural=struct_out,
    )
    struct_out = apply_locked_fragments_structural_overlay(
        variants=variants,
        structural=struct_out,
        locked_fragments=locked_fragments,
    )
    sources = JudgeSources(
        structural=tuple(s if s is not None else "llm" for s in struct_src),
        difficulty=tuple(d if d is not None else "llm" for d in diff_src),
        semantic=sem_src,
    )
    return struct_out, diff_out, semantic, gate_report, sources
