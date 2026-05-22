"""Voting layer — combines 3 judge verdicts into a per-variant decision.

Day 3 PR #15. Plan §4.4 voting rules:

  | Scenario                                         | Decision      |
  |--------------------------------------------------|---------------|
  | All 3 judges pass                                | keep          |
  | 2/3 judges pass                                  | warn          |
  | ≤1 judge pass                                    | repair        |
  | After max_retries on repair still ≤1 pass        | needs_review  |

Note: SemanticJudge runs once per set and produces a single pass/fail —
that one verdict is treated as the semantic vote for every variant in
the set. We don't try to attribute set-level problems (collisions,
duplicates) to individual variants here; the orchestrator (PR #16)
handles repair scoping.

The profile-distance check (methodology §3) is not in this module — it
runs in the orchestrator on the deterministic axes and can short-circuit
to repair regardless of judge votes (e.g. bloom_level mismatch is a hard
fail). Keeping voting LLM-only here makes it independently testable.
"""

from __future__ import annotations

from apps.api.pipeline import teacher_reasons as tr
from apps.api.pipeline.schemas import (
    DifficultyJudgeOutput,
    SemanticJudgeOutput,
    StructuralJudgeOutput,
    VotingDecision,
)


def vote_on_variant(
    *,
    variant_idx: int,
    structural: StructuralJudgeOutput,
    difficulty: DifficultyJudgeOutput,
    semantic: SemanticJudgeOutput,
    is_repair_attempt: bool = False,
) -> VotingDecision:
    """Compute one VotingDecision from three judge outputs.

    `is_repair_attempt=True` flips ≤1 pass into needs_review instead of
    repair — used when the orchestrator has exhausted its retry budget
    for this variant.
    """
    pass_count = sum(
        [structural.pass_, difficulty.pass_, semantic.pass_]
    )
    reasons: list[str] = []

    if not structural.pass_:
        reasons.append(
            tr.structural_reason(
                missing_count=len(structural.missing_invariants),
                reasoning=structural.reasoning,
            )
        )

    if not difficulty.pass_:
        reasons.append(
            tr.difficulty_reason(
                delta=difficulty.delta_estimate,
                reasoning=difficulty.reasoning,
            )
        )

    if not semantic.pass_:
        # Only attribute the semantic failure to this variant if it's
        # implicated in a collision/duplicate/copy involving this idx.
        implicated = (
            any(variant_idx in pair for pair in semantic.duplicate_pairs)
            or any(variant_idx in c.ids for c in semantic.answer_collisions)
            or any(variant_idx in pair for pair in semantic.trivial_copies)
        )
        if implicated:
            reasons.append(tr.semantic_reason(reasoning=semantic.reasoning))
        # If the variant isn't implicated, semantic.pass_=False still
        # counts against pass_count above — that's intentional, because
        # a set-level failure means the orchestrator needs to act.

    if pass_count == 3:
        decision = "keep"
    elif pass_count == 2:
        decision = "warn"
    elif is_repair_attempt:
        decision = "needs_review"
    else:
        decision = "repair"

    return VotingDecision(
        variant_idx=variant_idx,
        decision=decision,
        pass_count=pass_count,
        reasons=reasons,
    )
