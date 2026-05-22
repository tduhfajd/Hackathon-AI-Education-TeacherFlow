"""Teacher preference: optional answer-uniqueness enforcement."""

import pytest

from apps.api.pipeline.schemas import AnswerCollision, SemanticJudgeOutput
from apps.api.pipeline.semantic_preferences import apply_semantic_preferences


@pytest.mark.fast
def test_require_unique_answers_default_unchanged() -> None:
    semantic = SemanticJudgeOutput(
        answer_collisions=[AnswerCollision(answer="42", ids=[0, 1])],
        pass_=False,
        score=3,
        reasoning="collision",
    )
    out = apply_semantic_preferences(semantic, require_unique_answers=True)
    assert out.answer_collisions
    assert out.pass_ is False


@pytest.mark.fast
def test_relaxed_clears_collisions_and_passes() -> None:
    semantic = SemanticJudgeOutput(
        answer_collisions=[AnswerCollision(answer="42", ids=[0, 1])],
        pass_=False,
        score=3,
        reasoning="collision",
    )
    out = apply_semantic_preferences(semantic, require_unique_answers=False)
    assert out.answer_collisions == []
    assert out.pass_ is True


@pytest.mark.fast
def test_relaxed_keeps_duplicate_pair_fail() -> None:
    semantic = SemanticJudgeOutput(
        duplicate_pairs=[[0, 1]],
        pass_=False,
        score=2,
        reasoning="dup",
    )
    out = apply_semantic_preferences(semantic, require_unique_answers=False)
    assert out.duplicate_pairs == [[0, 1]]
    assert out.pass_ is False
