"""DifficultyJudge tests — cognitive load comparison.

Day 3 PR #14. Tests the difficulty_judge module (LLM dispatch) and the
DifficultyJudgeOutput schema validation (pass/delta_estimate consistency).

The live GigaChat call is NOT run in CI — that's what the cassette is
for. The cassette was recorded once via a manual live GigaChat run and
checked in. CI replays it with LLM_BACKEND=recorded.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from apps.api.pipeline.judges import difficulty_judge
from apps.api.pipeline.schemas import AnalyzerOutput, DifficultyJudgeOutput


# --- schema validation ----------------------------------------------------

@pytest.mark.fast
def test_difficulty_judge_output_pass_consistent_with_delta_zero() -> None:
    """delta=0 → pass=true."""
    out = DifficultyJudgeOutput(
        delta_estimate=0,
        pass_=True,
        score=10,
        reasoning="Сопоставимая сложность.",
    )
    assert out.pass_ is True
    assert out.delta_estimate == 0


@pytest.mark.fast
def test_difficulty_judge_output_pass_consistent_with_delta_one() -> None:
    """delta=+1 or -1 → pass=true (boundary)."""
    out_plus = DifficultyJudgeOutput(
        delta_estimate=1, pass_=True, score=8, reasoning="Немного сложнее."
    )
    out_minus = DifficultyJudgeOutput(
        delta_estimate=-1, pass_=True, score=8, reasoning="Немного легче."
    )
    assert out_plus.pass_ is True
    assert out_minus.pass_ is True


@pytest.mark.fast
def test_difficulty_judge_output_pass_consistent_with_delta_two() -> None:
    """abs(delta)=2 → pass=false."""
    out = DifficultyJudgeOutput(
        delta_estimate=2, pass_=False, score=5, reasoning="Заметно сложнее."
    )
    assert out.pass_ is False


@pytest.mark.fast
def test_difficulty_judge_output_derives_pass_from_delta_positive() -> None:
    """pass=true with delta=+2 is normalized to pass=false."""
    out = DifficultyJudgeOutput.model_validate(
        {
            "delta_estimate": 2,
            "pass": True,
            "score": 5,
            "reasoning": "Заметно сложнее.",
        }
    )
    assert out.pass_ is False


@pytest.mark.fast
def test_difficulty_judge_output_derives_pass_from_boundary_delta() -> None:
    """pass=false with delta=+1 is normalized to pass=true."""
    out = DifficultyJudgeOutput.model_validate(
        {
            "delta_estimate": 1,
            "pass": False,
            "score": 8,
            "reasoning": "Немного сложнее.",
        }
    )
    assert out.pass_ is True


@pytest.mark.fast
def test_difficulty_judge_output_rejects_delta_out_of_range() -> None:
    """delta_estimate must be in [-3, +3]."""
    with pytest.raises(ValidationError):
        DifficultyJudgeOutput(
            delta_estimate=5, pass_=False, score=0, reasoning="Слишком большой delta."
        )


@pytest.mark.fast
def test_difficulty_judge_output_alias_pass() -> None:
    """Field 'pass' is aliased to 'pass_' for Python keyword avoidance."""
    out = DifficultyJudgeOutput.model_validate(
        {
            "delta_estimate": 0,
            "pass": True,
            "score": 10,
            "reasoning": "OK",
        }
    )
    assert out.pass_ is True


# --- difficulty_judge module ----------------------------------------------

@pytest.mark.fast
def test_difficulty_judge_fake_backend_loads_fixture() -> None:
    """LLM_BACKEND=fake (default) loads the canned fixture and strips _meta."""
    profile = AnalyzerOutput(
        subject="math",
        steps=2,
        operations=["умножение", "деление"],
        bloom_level="apply",
        lexical_complexity="A2",
        answer_form="число",
        invariants=["задача на дроби", "формат: a/b от c"],
        numeric_range_class="int_0_100",
        solution_uniqueness="unique",
    )
    out = difficulty_judge(
        reference_text="Найдите 3/4 от числа 60.",
        variant_text="Найдите 2/5 от числа 80.",
        reference_profile=profile,
        fixture_id="m01",
        variant_idx=0,
    )
    assert out.pass_ is True
    assert out.delta_estimate == 0
    assert out.score == 10


def test_difficulty_judge_recorded_backend_replays_cassette() -> None:
    """LLM_BACKEND=recorded replays the cassette from tests/cassettes/.

    Not marked `fast` — exercises full render_messages → schema validation.
    """
    import os

    os.environ["LLM_BACKEND"] = "recorded"
    try:
        profile = AnalyzerOutput(
            subject="math",
            steps=2,
            operations=["умножение", "деление"],
            bloom_level="apply",
            lexical_complexity="A2",
            answer_form="число",
            invariants=[
                "задача на нахождение дроби от числа",
                "формат: 'найти a/b от c'",
                "результат — целое число",
                "числа в диапазоне 0-100",
                "требуется два арифметических действия",
            ],
            numeric_range_class="int_0_100",
            solution_uniqueness="unique",
        )
        out = difficulty_judge(
            reference_text="Найдите 3/4 от числа 60.",
            variant_text="Найдите 2/5 от числа 80.",
            reference_profile=profile,
            fixture_id="m01",
            variant_idx=0,
        )
        assert out.pass_ is True
        assert out.delta_estimate == 0
    finally:
        os.environ.pop("LLM_BACKEND", None)


@pytest.mark.fast
def test_difficulty_judge_gigachat_backend_calls_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LLM_BACKEND", "gigachat")
    seen: dict[str, object] = {}

    class StubGigaChatClient:
        def __init__(self, **kwargs):  # type: ignore[no-untyped-def]
            seen["init"] = kwargs

        def call(self, **kwargs):  # type: ignore[no-untyped-def]
            seen.update(kwargs)
            return DifficultyJudgeOutput(
                delta_estimate=0,
                pass_=True,
                score=10,
                reasoning="OK",
            )

    monkeypatch.setattr("apps.api.pipeline.judges.difficulty.GigaChatClient", StubGigaChatClient)
    profile = AnalyzerOutput(
        subject="math",
        steps=1,
        operations=["сложение"],
        bloom_level="apply",
        lexical_complexity="A1",
        answer_form="число",
        invariants=["пример на сложение"],
        numeric_range_class="int_0_100",
        solution_uniqueness="unique",
    )

    out = difficulty_judge(
        reference_text="1+1=",
        variant_text="2+3=",
        reference_profile=profile,
        fixture_id="m01",
        variant_idx=0,
    )

    assert out.pass_ is True
    assert seen["init"] == {"model": "GigaChat-2"}
    assert seen["prompt"] == "difficulty_judge"
    assert seen["variables"]["reference_text"] == "1+1="  # type: ignore[index]
    assert seen["variables"]["variant_text"] == "2+3="  # type: ignore[index]
