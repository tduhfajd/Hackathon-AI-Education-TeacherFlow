"""SemanticJudge tests — set-level uniqueness checks.

Day 3 PR #15. Tests the semantic_judge module (LLM dispatch) and the
SemanticJudgeOutput schema validation (pass/problems consistency,
pair shape).
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from apps.api.pipeline.judges import semantic_judge
from apps.api.pipeline.schemas import (
    AnswerCollision,
    GeneratedVariant,
    GeneratorOutput,
    SemanticJudgeOutput,
)


# --- schema validation ----------------------------------------------------

@pytest.mark.fast
def test_semantic_judge_output_pass_requires_empty_problems() -> None:
    """pass=true with non-empty problem list is a contradiction."""
    with pytest.raises(ValidationError, match="pass=true but"):
        SemanticJudgeOutput(
            duplicate_pairs=[[0, 1]],
            answer_collisions=[],
            trivial_copies=[],
            pass_=True,
            score=10,
            reasoning="OK",
        )


@pytest.mark.fast
def test_semantic_judge_output_fail_requires_problems() -> None:
    """pass=false with all empty problem lists is a contradiction."""
    with pytest.raises(ValidationError, match="pass=false but no problems"):
        SemanticJudgeOutput(
            duplicate_pairs=[],
            answer_collisions=[],
            trivial_copies=[],
            pass_=False,
            score=2,
            reasoning="Something wrong but unspecified.",
        )


@pytest.mark.fast
def test_semantic_judge_output_rejects_malformed_pair() -> None:
    """Pair [i, j] must have i<j and exactly 2 elements."""
    with pytest.raises(ValidationError, match="duplicate_pairs"):
        SemanticJudgeOutput(
            duplicate_pairs=[[2, 1]],  # i>j
            answer_collisions=[],
            trivial_copies=[],
            pass_=False,
            score=4,
            reasoning="Bad pair shape.",
        )


@pytest.mark.fast
def test_semantic_judge_output_valid_pass() -> None:
    """Empty problems + pass=true."""
    out = SemanticJudgeOutput(
        duplicate_pairs=[],
        answer_collisions=[],
        trivial_copies=[],
        pass_=True,
        score=10,
        reasoning="All unique.",
    )
    assert out.pass_ is True


@pytest.mark.fast
def test_semantic_judge_output_valid_with_collision() -> None:
    """Answer collision → pass=false."""
    out = SemanticJudgeOutput(
        duplicate_pairs=[],
        answer_collisions=[AnswerCollision(ids=[0, 2], answer="45")],
        trivial_copies=[],
        pass_=False,
        score=4,
        reasoning="Variants 0 and 2 both produce answer 45.",
    )
    assert out.pass_ is False
    assert out.answer_collisions[0].ids == [0, 2]


# --- semantic_judge module ------------------------------------------------

@pytest.mark.fast
def test_semantic_judge_fake_backend_loads_fixture() -> None:
    """LLM_BACKEND=fake (default) loads the canned fixture."""
    variants = GeneratorOutput(
        variants=[
            GeneratedVariant(idx=0, text="Найдите 2/5 от числа 80.", answer="32"),
            GeneratedVariant(idx=1, text="Найдите 3/8 от числа 56.", answer="21"),
            GeneratedVariant(idx=2, text="Найдите 5/6 от числа 42.", answer="35"),
        ]
    )
    out = semantic_judge(
        reference_text="Найдите 3/4 от числа 60.",
        variants=variants,
        fixture_id="m01",
    )
    assert out.pass_ is True
    assert out.score == 10
    assert out.duplicate_pairs == []


def test_semantic_judge_recorded_backend_replays_cassette() -> None:
    """LLM_BACKEND=recorded replays the cassette."""
    import os

    os.environ["LLM_BACKEND"] = "recorded"
    try:
        variants = GeneratorOutput(
            variants=[
                GeneratedVariant(idx=0, text="Найдите 2/5 от числа 80.", answer="32"),
                GeneratedVariant(idx=1, text="Найдите 3/8 от числа 56.", answer="21"),
                GeneratedVariant(idx=2, text="Найдите 5/6 от числа 42.", answer="35"),
            ]
        )
        out = semantic_judge(
            reference_text="Найдите 3/4 от числа 60.",
            variants=variants,
            fixture_id="m01",
        )
        assert out.pass_ is True
        assert out.score == 10
    finally:
        os.environ.pop("LLM_BACKEND", None)


@pytest.mark.fast
def test_semantic_judge_gigachat_backend_calls_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LLM_BACKEND", "gigachat")
    seen: dict[str, object] = {}

    class StubGigaChatClient:
        def __init__(self, **kwargs):  # type: ignore[no-untyped-def]
            seen["init"] = kwargs

        def call(self, **kwargs):  # type: ignore[no-untyped-def]
            seen.update(kwargs)
            return SemanticJudgeOutput(
                duplicate_pairs=[],
                answer_collisions=[],
                trivial_copies=[],
                pass_=True,
                score=10,
                reasoning="OK",
            )

    monkeypatch.setattr("apps.api.pipeline.judges.semantic.GigaChatClient", StubGigaChatClient)
    variants = GeneratorOutput(
        variants=[
            GeneratedVariant(idx=0, text="1+1=", answer="2"),
            GeneratedVariant(idx=1, text="2+2=", answer="4"),
        ]
    )

    out = semantic_judge(reference_text="3+3=", variants=variants, fixture_id="m01")

    assert out.pass_ is True
    assert seen["init"] == {"model": "GigaChat-2"}
    assert seen["prompt"] == "semantic_judge"
    assert seen["variables"]["reference_text"] == "3+3="  # type: ignore[index]
