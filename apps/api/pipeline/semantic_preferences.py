"""Apply teacher generation preferences to set-level semantic verdicts."""

from __future__ import annotations

from apps.api.pipeline.schemas import SemanticJudgeOutput


def apply_semantic_preferences(
    semantic: SemanticJudgeOutput,
    *,
    require_unique_answers: bool,
) -> SemanticJudgeOutput:
    """When the teacher disables answer-uniqueness checks, drop answer collisions only.

    Duplicate formulations and trivial copies still fail semantic — those are
    separate checklist requirements (§3.3, antipattern gate).
    """
    if require_unique_answers or not semantic.answer_collisions:
        return semantic
    collisions_cleared = semantic.model_copy(update={"answer_collisions": []})
    still_failing = bool(
        collisions_cleared.duplicate_pairs or collisions_cleared.trivial_copies
    )
    if still_failing:
        return collisions_cleared
    return collisions_cleared.model_copy(update={"pass_": True})
