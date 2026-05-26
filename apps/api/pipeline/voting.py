"""Voting layer — combines 3 judge verdicts into a per-variant decision.

Day 3 PR #15. Plan §4.4 voting rules:

  | Scenario                                         | Decision      |
  |--------------------------------------------------|---------------|
  | All 3 judges pass                                | keep          |
  | 2/3 judges pass (no structural/difficulty hard fail) | warn      |
  | StructuralJudge fail                             | repair        |
  | 2/3 pass but |difficulty.delta| > 1             | repair        |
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

    implicated = (
        any(variant_idx in pair for pair in semantic.duplicate_pairs)
        or any(variant_idx in c.ids for c in semantic.answer_collisions)
        or any(variant_idx in pair for pair in semantic.trivial_copies)
    )
    if not semantic.pass_:
        # Only attribute the semantic failure to this variant if it's
        # implicated in a collision/duplicate/copy involving this idx.
        if implicated:
            reasons.append(tr.semantic_reason(reasoning=semantic.reasoning))
        # If the variant isn't implicated, semantic.pass_=False still
        # counts against pass_count above — that's intentional, because
        # a set-level failure means the orchestrator needs to act.

    in_trivial = any(variant_idx in pair for pair in semantic.trivial_copies)
    in_duplicate = any(variant_idx in pair for pair in semantic.duplicate_pairs)
    in_collision = any(variant_idx in c.ids for c in semantic.answer_collisions)
    trivial_only = (
        not semantic.pass_
        and implicated
        and in_trivial
        and not in_duplicate
        and not in_collision
    )
    # Uniqueness violations on *this* variant are never a soft warn (antipattern
    # gate + teacher UX: duplicate answer / near-copy → must repair).
    semantic_hard_fail = not semantic.pass_ and implicated and not trivial_only
    # Material difficulty drift (methodology: |delta| > 1) must not downgrade to warn.
    difficulty_hard_fail = not difficulty.pass_ and abs(difficulty.delta_estimate) > 1
    # Structural mismatch (invariants / numbered items) must trigger repair, not warn.
    structural_hard_fail = not structural.pass_

    if pass_count == 3:
        decision = "keep"
    elif semantic_hard_fail:
        decision = "needs_review" if is_repair_attempt else "repair"
    elif difficulty_hard_fail:
        decision = "needs_review" if is_repair_attempt else "repair"
    elif structural_hard_fail:
        decision = "needs_review" if is_repair_attempt else "repair"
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
