"""Voting layer tests — combining 3 judge outputs into per-variant decisions.

Day 3 PR #15. Tests vote_on_variant() against plan §4.4 rules:
  - All 3 pass    → keep
  - 2/3 pass (no structural/difficulty hard fail) → warn
  - ≤1 pass       → repair (or needs_review on retry exhaustion)
"""

from __future__ import annotations

import pytest

from apps.api.pipeline.schemas import (
    AnswerCollision,
    DifficultyJudgeOutput,
    SemanticJudgeOutput,
    StructuralJudgeOutput,
)
from apps.api.pipeline.voting import vote_on_variant


def _structural_pass() -> StructuralJudgeOutput:
    return StructuralJudgeOutput(
        pass_=True, missing_invariants=[], extras=[], score=10,
        reasoning="All invariants preserved.",
    )


def _structural_fail() -> StructuralJudgeOutput:
    return StructuralJudgeOutput(
        pass_=False, missing_invariants=["формат изменён"], extras=[], score=3,
        reasoning="Format invariant violated.",
    )


def _difficulty_pass(delta: int = 0) -> DifficultyJudgeOutput:
    return DifficultyJudgeOutput(
        delta_estimate=delta, pass_=True, score=10,
        reasoning="Comparable difficulty.",
    )


def _difficulty_fail(delta: int = 2) -> DifficultyJudgeOutput:
    return DifficultyJudgeOutput(
        delta_estimate=delta, pass_=False, score=4,
        reasoning="Notably harder.",
    )


def _semantic_pass() -> SemanticJudgeOutput:
    return SemanticJudgeOutput(
        duplicate_pairs=[], answer_collisions=[], trivial_copies=[],
        pass_=True, score=10, reasoning="All unique.",
    )


def _semantic_fail_with(idx: int) -> SemanticJudgeOutput:
    """Semantic fail where `idx` is involved in an answer collision."""
    return SemanticJudgeOutput(
        duplicate_pairs=[],
        answer_collisions=[AnswerCollision(ids=[idx, (idx + 1) % 3], answer="45")],
        trivial_copies=[],
        pass_=False, score=4,
        reasoning=f"Variants {idx} and {(idx + 1) % 3} share answer 45.",
    )


@pytest.mark.fast
def test_vote_all_pass_keeps_variant() -> None:
    decision = vote_on_variant(
        variant_idx=0,
        structural=_structural_pass(),
        difficulty=_difficulty_pass(),
        semantic=_semantic_pass(),
    )
    assert decision.decision == "keep"
    assert decision.pass_count == 3
    assert decision.reasons == []


@pytest.mark.fast
def test_vote_two_pass_material_difficulty_repairs() -> None:
    """|delta| > 1 is not a soft warn — antipattern gate + methodology §3."""
    decision = vote_on_variant(
        variant_idx=0,
        structural=_structural_pass(),
        difficulty=_difficulty_fail(delta=2),
        semantic=_semantic_pass(),
    )
    assert decision.decision == "repair"
    assert decision.pass_count == 2
    assert any("Сложность" in r for r in decision.reasons)


@pytest.mark.fast
def test_vote_two_pass_structural_fail_repairs() -> None:
    """Structural fail must not downgrade to warn when difficulty/semantic pass."""
    decision = vote_on_variant(
        variant_idx=0,
        structural=_structural_fail(),
        difficulty=_difficulty_pass(),
        semantic=_semantic_pass(),
    )
    assert decision.decision == "repair"
    assert decision.pass_count == 2
    assert any("Структура" in r for r in decision.reasons)


@pytest.mark.fast
def test_vote_one_pass_repairs() -> None:
    decision = vote_on_variant(
        variant_idx=0,
        structural=_structural_fail(),
        difficulty=_difficulty_fail(),
        semantic=_semantic_pass(),
    )
    assert decision.decision == "repair"
    assert decision.pass_count == 1
    assert any("Структура" in r for r in decision.reasons)
    assert any("Сложность" in r for r in decision.reasons)


@pytest.mark.fast
def test_vote_zero_pass_repairs() -> None:
    decision = vote_on_variant(
        variant_idx=0,
        structural=_structural_fail(),
        difficulty=_difficulty_fail(),
        semantic=_semantic_fail_with(0),
    )
    assert decision.decision == "repair"
    assert decision.pass_count == 0
    assert len(decision.reasons) == 3


@pytest.mark.fast
def test_vote_one_pass_after_retry_needs_review() -> None:
    """When the orchestrator exhausts retries, repair → needs_review."""
    decision = vote_on_variant(
        variant_idx=0,
        structural=_structural_fail(),
        difficulty=_difficulty_fail(),
        semantic=_semantic_pass(),
        is_repair_attempt=True,
    )
    assert decision.decision == "needs_review"
    assert decision.pass_count == 1


@pytest.mark.fast
def test_vote_semantic_fail_on_other_variant_still_counts_against_this_one() -> None:
    """Set-level semantic fail counts toward pass_count even if this variant
    isn't directly implicated — the set has a problem."""
    # Collision is between variants 1 and 2; we vote on variant 0.
    sem = SemanticJudgeOutput(
        duplicate_pairs=[],
        answer_collisions=[AnswerCollision(ids=[1, 2], answer="45")],
        trivial_copies=[],
        pass_=False, score=4, reasoning="Collision between 1 and 2.",
    )
    decision = vote_on_variant(
        variant_idx=0,
        structural=_structural_pass(),
        difficulty=_difficulty_pass(),
        semantic=sem,
    )
    assert decision.pass_count == 2
    assert decision.decision == "warn"
    # Not implicated → no semantic reason added for this variant.
    assert not any("Уникальность" in r for r in decision.reasons)


@pytest.mark.fast
def test_vote_semantic_fail_implicated_attaches_reason() -> None:
    """When this variant IS in a collision, attach the semantic reason."""
    sem = SemanticJudgeOutput(
        duplicate_pairs=[],
        answer_collisions=[AnswerCollision(ids=[0, 2], answer="45")],
        trivial_copies=[],
        pass_=False, score=4, reasoning="Variants 0 and 2 share 45.",
    )
    decision = vote_on_variant(
        variant_idx=0,
        structural=_structural_pass(),
        difficulty=_difficulty_pass(),
        semantic=sem,
    )
    assert decision.pass_count == 2
    assert decision.decision == "repair"
    assert any("Уникальность" in r for r in decision.reasons)


@pytest.mark.fast
def test_vote_trivial_copy_only_with_two_passes_warns() -> None:
    sem = SemanticJudgeOutput(
        duplicate_pairs=[],
        answer_collisions=[],
        trivial_copies=[[0, 1]],
        pass_=False,
        score=4,
        reasoning="Only numbers changed from reference.",
    )
    decision = vote_on_variant(
        variant_idx=0,
        structural=_structural_pass(),
        difficulty=_difficulty_pass(),
        semantic=sem,
    )
    assert decision.pass_count == 2
    assert decision.decision == "warn"


@pytest.mark.fast
def test_vote_semantic_duplicate_pair_repairs() -> None:
    sem = SemanticJudgeOutput(
        duplicate_pairs=[(0, 1)],
        answer_collisions=[],
        trivial_copies=[],
        pass_=False,
        score=4,
        reasoning="Near-duplicate phrasing.",
    )
    decision = vote_on_variant(
        variant_idx=0,
        structural=_structural_pass(),
        difficulty=_difficulty_pass(),
        semantic=sem,
    )
    assert decision.decision == "repair"
    assert any("Уникальность" in r for r in decision.reasons)
