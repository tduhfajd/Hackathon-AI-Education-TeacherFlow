"""Deterministic profile-distance gate — methodology §3 + policy YAML thresholds.

Compares the reference AnalyzerOutput (original task) with a per-variant profile
(typically from ``analyze(variant.text)``) and returns pass / warn / fail:

  - pass — all axes within threshold
  - warn — exactly one soft axis exceeds (steps, operations, lexical CEFR)
  - fail — two+ soft axes OR any strict axis exceeds
            (bloom_level, answer_form, numeric_range_class, …)

Strict-axis failures force ``repair`` in the orchestrator regardless of LLM judges.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any, Literal

from apps.api.config import get_settings
from apps.api.llm.base import LLMError
from apps.api.policies.loader import (
    PolicyDocument,
    load_policy_document,
    resolve_policy_for_subject,
    resolve_policy_stem,
    strict_axes_for_policy,
)
import os

from apps.api.pipeline.analyzer import analyze
from apps.api.pipeline.profile_batch import batch_variant_profiles_lite
from apps.api.pipeline import teacher_reasons as tr
from apps.api.pipeline.worksheet_strip import is_multi_item_worksheet
from apps.api.pipeline.schemas import (
    AnalyzerOutput,
    GeneratedVariant,
    GeneratorOutput,
    VotingDecision,
)

_BLOOM_RANK: dict[str, int] = {
    "remember": 1,
    "understand": 2,
    "apply": 3,
    "analyze": 4,
    "evaluate": 5,
    "create": 6,
}
_CEFR_RANK: dict[str, int] = {"A1": 0, "A2": 1, "B1": 2, "B2": 3, "C1": 4}

# Nested lexical thresholds in YAML apply to text metrics we do not extract yet;
# proxy with the analyzer's CEFR lexical_complexity enum (goldset: lexical_jump).
_LEXICAL_CEFR_MAX_DELTA = 1


@dataclass(frozen=True)
class AxisExceedance:
    axis: str
    detail: str
    is_strict: bool


@dataclass(frozen=True)
class ProfileDistanceResult:
    verdict: Literal["pass", "warn", "fail"]
    exceedances: tuple[AxisExceedance, ...]

    @property
    def forces_repair(self) -> bool:
        return self.verdict == "fail"

    @property
    def reasons(self) -> list[str]:
        return [e.detail for e in self.exceedances]


def _align_worksheet_operations(
    reference: AnalyzerOutput,
    profiles: dict[int, AnalyzerOutput],
    *,
    reference_text: str | None,
) -> dict[int, AnalyzerOutput]:
    """On multi-item worksheets, per-item ops differ — use reference ops for gating."""
    if not profiles or not reference_text:
        return profiles
    if not is_multi_item_worksheet(reference_text):
        return profiles
    aligned: dict[int, AnalyzerOutput] = {}
    for idx, prof in profiles.items():
        aligned[idx] = prof.model_copy(update={"operations": list(reference.operations)})
    return aligned


def profiles_for_variants(
    *,
    reference: AnalyzerOutput,
    variants: GeneratorOutput,
    fixture_id: str,
    request_id: str | None,
    reference_text: str | None = None,
) -> dict[int, AnalyzerOutput]:
    """Collect per-variant profiles — generator snapshot first (plan P2).

    Falls back to per-text ``analyze()`` only for variants missing ``profile``.
    Under ``LLM_BACKEND=fake`` missing profiles reuse the reference profile so
    unit tests stay stable without N analyzer fixtures.
    """
    variant_list = variants.variants
    if not variant_list:
        return {}

    profiles: dict[int, AnalyzerOutput] = {}
    missing: list[GeneratedVariant] = []
    for v in variant_list:
        if v.profile is not None:
            profiles[v.idx] = v.profile.to_analyzer_output(reference.subject)
        else:
            missing.append(v)

    if not missing:
        return _align_worksheet_operations(
            reference, profiles, reference_text=reference_text
        )

    backend = os.environ.get("LLM_BACKEND", "fake")
    if backend == "fake":
        for v in missing:
            profiles[v.idx] = reference
        return _align_worksheet_operations(
            reference, profiles, reference_text=reference_text
        )

    # P2-C: one Lite batch instead of N× Pro analyze (or english reference hack).
    try:
        batched = batch_variant_profiles_lite(
            reference=reference,
            variants=missing,
            fixture_id=fixture_id,
            request_id=request_id,
        )
        for v in missing:
            if v.idx in batched:
                profiles[v.idx] = batched[v.idx]
        still_missing = [v for v in missing if v.idx not in profiles]
        if not still_missing:
            return _align_worksheet_operations(
                reference, profiles, reference_text=reference_text
            )
        missing = still_missing
    except LLMError:
        pass

    # Last resort for English until all generator cassettes carry profiles.
    if reference.subject == "english":
        for v in missing:
            profiles[v.idx] = reference
        return _align_worksheet_operations(
            reference, profiles, reference_text=reference_text
        )

    max_workers = max(1, min(get_settings().judge_parallelism, len(missing)))

    def _run(v: GeneratedVariant) -> tuple[int, AnalyzerOutput]:
        return v.idx, analyze(
            task_text=v.text,
            fixture_id=fixture_id,
            request_id=request_id,
        )

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(_run, v) for v in missing]
        for future in futures:
            idx, prof = future.result()
            profiles[idx] = prof

    return _align_worksheet_operations(
        reference, profiles, reference_text=reference_text
    )


def analyze_variant_profiles(
    *,
    variants: GeneratorOutput,
    fixture_id: str,
    request_id: str | None,
    reference: AnalyzerOutput | None = None,
) -> dict[int, AnalyzerOutput]:
    """Per-variant profiles — use ``profiles_for_variants`` when reference is known."""
    if reference is not None:
        return profiles_for_variants(
            reference=reference,
            variants=variants,
            fixture_id=fixture_id,
            request_id=request_id,
        )

    variant_list = variants.variants
    if not variant_list:
        return {}

    max_workers = max(1, min(get_settings().judge_parallelism, len(variant_list)))
    profiles: dict[int, AnalyzerOutput] = {}

    def _run(v_idx: int, text: str) -> tuple[int, AnalyzerOutput]:
        return v_idx, analyze(
            task_text=text,
            fixture_id=fixture_id,
            request_id=request_id,
        )

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [
            executor.submit(_run, v.idx, v.text) for v in variant_list
        ]
        for future in futures:
            idx, prof = future.result()
            profiles[idx] = prof
    return profiles


def policy_document_for_subject(
    subject: str,
    *,
    course_slug: str | None = None,
    method_family: str | None = None,
) -> PolicyDocument:
    stem = resolve_policy_stem(
        subject,
        course_slug=course_slug,
        method_family=method_family,
    )
    return load_policy_document(stem)


def compute_profile_distance(
    *,
    reference: AnalyzerOutput,
    variant: AnalyzerOutput,
    policy: PolicyDocument | None = None,
    reference_text: str | None = None,
) -> ProfileDistanceResult:
    """Compare two profiles using merged policy thresholds."""
    doc = policy or policy_document_for_subject(
        reference.subject,
        course_slug=reference.course_slug,
        method_family=reference.method_family,
    )
    strict_axes = strict_axes_for_policy(doc)
    exceedances: list[AxisExceedance] = []

    thresholds = doc.thresholds
    exceedances.extend(_check_steps(reference, variant, thresholds.get("steps")))
    if not (reference_text and is_multi_item_worksheet(reference_text)):
        exceedances.extend(_check_operations(reference, variant, thresholds.get("operations")))
    exceedances.extend(
        _check_bloom(reference, variant, thresholds.get("bloom_level"), strict_axes)
    )
    exceedances.extend(
        _check_answer_form(reference, variant, thresholds.get("answer_form"), strict_axes)
    )
    exceedances.extend(_check_lexical_cefr(reference, variant, thresholds.get("lexical_complexity")))
    exceedances.extend(_check_math_fields(reference, variant, thresholds, strict_axes))
    exceedances.extend(_check_english_fields(reference, variant, thresholds, strict_axes))

    if not exceedances:
        return ProfileDistanceResult(verdict="pass", exceedances=())

    strict_count = sum(1 for e in exceedances if e.is_strict)
    if strict_count > 0 or len(exceedances) >= 2:
        return ProfileDistanceResult(verdict="fail", exceedances=tuple(exceedances))
    return ProfileDistanceResult(verdict="warn", exceedances=tuple(exceedances))


def apply_profile_distance_gate(
    decision: VotingDecision,
    profile_distance: ProfileDistanceResult,
    *,
    is_repair_attempt: bool,
) -> VotingDecision:
    """Merge deterministic profile verdict into a judge-based VotingDecision."""
    if profile_distance.verdict == "pass":
        return decision

    reasons = list(decision.reasons) + profile_distance.reasons

    if profile_distance.forces_repair:
        new_decision: Literal["keep", "warn", "repair", "needs_review"] = (
            "needs_review" if is_repair_attempt else "repair"
        )
        return VotingDecision(
            variant_idx=decision.variant_idx,
            decision=new_decision,
            pass_count=decision.pass_count,
            reasons=reasons,
        )

    # warn: downgrade keep → warn; leave repair/needs_review unchanged
    if decision.decision == "keep":
        return VotingDecision(
            variant_idx=decision.variant_idx,
            decision="warn",
            pass_count=decision.pass_count,
            reasons=reasons,
        )
    return VotingDecision(
        variant_idx=decision.variant_idx,
        decision=decision.decision,
        pass_count=decision.pass_count,
        reasons=reasons,
    )


def _max_delta(spec: Any, default: int = 1) -> int:
    if isinstance(spec, dict):
        raw = spec.get("max_delta", default)
        if isinstance(raw, (int, float)):
            return int(raw)
    return default


def _threshold_type(spec: Any) -> str | None:
    if isinstance(spec, dict):
        t = spec.get("type")
        return str(t) if t is not None else None
    return None


def _check_steps(
    reference: AnalyzerOutput, variant: AnalyzerOutput, spec: Any
) -> list[AxisExceedance]:
    if not spec:
        return []
    delta = abs(variant.steps - reference.steps)
    limit = _max_delta(spec, 1)
    if delta <= limit:
        return []
    return [
        AxisExceedance(
            axis="steps",
            detail=tr.steps_exceedance(
                ref_steps=reference.steps,
                var_steps=variant.steps,
                delta=delta,
                limit=limit,
            ),
            is_strict=False,
        )
    ]


def _check_operations(
    reference: AnalyzerOutput, variant: AnalyzerOutput, spec: Any
) -> list[AxisExceedance]:
    if not spec:
        return []
    ref_ops = set(reference.operations)
    var_ops = set(variant.operations)
    delta = len(ref_ops.symmetric_difference(var_ops))
    limit = _max_delta(spec, 1)
    if delta <= limit:
        return []
    return [
        AxisExceedance(
            axis="operations",
            detail=tr.operations_exceedance(
                ref_ops=ref_ops,
                var_ops=var_ops,
                delta=delta,
                limit=limit,
            ),
            is_strict=False,
        )
    ]


def _check_bloom(
    reference: AnalyzerOutput,
    variant: AnalyzerOutput,
    spec: Any,
    strict_axes: frozenset[str],
) -> list[AxisExceedance]:
    if not spec:
        return []
    delta = abs(_BLOOM_RANK[variant.bloom_level] - _BLOOM_RANK[reference.bloom_level])
    limit = _max_delta(spec, 0)
    if delta <= limit:
        return []
    return [
        AxisExceedance(
            axis="bloom_level",
            detail=tr.bloom_exceedance(
                ref=reference.bloom_level,
                var=variant.bloom_level,
            ),
            is_strict="bloom_level" in strict_axes,
        )
    ]


def _check_answer_form(
    reference: AnalyzerOutput,
    variant: AnalyzerOutput,
    spec: Any,
    strict_axes: frozenset[str],
) -> list[AxisExceedance]:
    if not spec:
        return []
    if variant.answer_form == reference.answer_form:
        return []
    return [
        AxisExceedance(
            axis="answer_form",
            detail=tr.answer_form_exceedance(
                ref=reference.answer_form,
                var=variant.answer_form,
            ),
            is_strict="answer_form" in strict_axes,
        )
    ]


def _check_lexical_cefr(
    reference: AnalyzerOutput, variant: AnalyzerOutput, spec: Any
) -> list[AxisExceedance]:
    if not spec:
        return []
    delta = abs(_CEFR_RANK[variant.lexical_complexity] - _CEFR_RANK[reference.lexical_complexity])
    limit = _LEXICAL_CEFR_MAX_DELTA
    if delta <= limit:
        return []
    return [
        AxisExceedance(
            axis="lexical_complexity",
            detail=tr.lexical_cefr_exceedance(
                ref=reference.lexical_complexity,
                var=variant.lexical_complexity,
            ),
            is_strict=False,
        )
    ]


def _check_math_fields(
    reference: AnalyzerOutput,
    variant: AnalyzerOutput,
    thresholds: dict[str, Any],
    strict_axes: frozenset[str],
) -> list[AxisExceedance]:
    out: list[AxisExceedance] = []
    for field in ("numeric_range_class", "solution_uniqueness"):
        spec = thresholds.get(field)
        if not spec or reference.subject != "math":
            continue
        ref_val = getattr(reference, field)
        var_val = getattr(variant, field)
        if ref_val is None or var_val is None:
            continue
        if _threshold_type(spec) == "equality" and ref_val != var_val:
            out.append(
                AxisExceedance(
                    axis=field,
                    detail=tr.field_mismatch_exceedance(
                        label=field,
                        ref=str(ref_val),
                        var=str(var_val),
                    ),
                    is_strict=field in strict_axes,
                )
            )
    return out


def _check_english_fields(
    reference: AnalyzerOutput,
    variant: AnalyzerOutput,
    thresholds: dict[str, Any],
    strict_axes: frozenset[str],
) -> list[AxisExceedance]:
    out: list[AxisExceedance] = []
    if reference.subject != "english":
        return out

    cefr_spec = thresholds.get("cefr_level")
    if cefr_spec and reference.cefr_level and variant.cefr_level:
        if reference.cefr_level != variant.cefr_level:
            out.append(
                AxisExceedance(
                    axis="cefr_level",
                    detail=tr.cefr_level_exceedance(
                        ref=reference.cefr_level,
                        var=variant.cefr_level,
                    ),
                    is_strict="cefr_level" in strict_axes,
                )
            )

    grammar_spec = thresholds.get("grammar_targets")
    if grammar_spec and reference.grammar_targets is not None and variant.grammar_targets is not None:
        ref_set = set(reference.grammar_targets)
        var_set = set(variant.grammar_targets)
        extra = var_set - ref_set
        if _threshold_type(grammar_spec) == "subset" and extra:
            out.append(
                AxisExceedance(
                    axis="grammar_targets",
                    detail=tr.grammar_extra_exceedance(extra=extra),
                    is_strict="grammar_targets" in strict_axes,
                )
            )
        elif ref_set != var_set:
            sym = len(ref_set.symmetric_difference(var_set))
            if sym > 0:
                out.append(
                    AxisExceedance(
                        axis="grammar_targets",
                        detail=tr.grammar_drift_exceedance(sym=sym),
                        is_strict="grammar_targets" in strict_axes,
                    )
                )
    return out
