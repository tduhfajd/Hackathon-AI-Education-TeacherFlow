"""StructuralJudge tests — invariant preservation checks.

Day 3 PR #13. Tests the structural_judge module (LLM dispatch) and the
StructuralJudgeOutput schema validation (pass/missing_invariants consistency).

The live closerouter call is NOT run in CI — that's what the cassette
is for. The cassette was recorded once via a manual closerouter run and
checked in. CI replays it with LLM_BACKEND=recorded.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from apps.api.pipeline.judges import structural_judge
from apps.api.pipeline.schemas import AnalyzerOutput, StructuralJudgeOutput


# --- schema validation ----------------------------------------------------

@pytest.mark.fast
def test_structural_judge_output_pass_requires_empty_missing() -> None:
    """pass=true but missing_invariants non-empty is a contradiction."""
    with pytest.raises(ValidationError, match="pass=true but missing_invariants"):
        StructuralJudgeOutput(
            pass_=True,
            missing_invariants=["формат нарушен"],
            extras=[],
            score=10,
            reasoning="Все инварианты сохранены.",
        )


@pytest.mark.fast
def test_structural_judge_output_fail_requires_nonempty_missing() -> None:
    """pass=false but missing_invariants empty is a contradiction."""
    with pytest.raises(ValidationError, match="pass=false but missing_invariants is empty"):
        StructuralJudgeOutput(
            pass_=False,
            missing_invariants=[],
            extras=[],
            score=3,
            reasoning="Вариант не соответствует эталону.",
        )


@pytest.mark.fast
def test_structural_judge_output_valid_pass() -> None:
    """Valid pass verdict."""
    out = StructuralJudgeOutput(
        pass_=True,
        missing_invariants=[],
        extras=[],
        score=10,
        reasoning="Все инварианты сохранены.",
    )
    assert out.pass_ is True
    assert out.score == 10


@pytest.mark.fast
def test_structural_judge_output_valid_fail() -> None:
    """Valid fail verdict."""
    out = StructuralJudgeOutput(
        pass_=False,
        missing_invariants=["формат условия изменён"],
        extras=["добавлен контекст про магазин"],
        score=4,
        reasoning="Формат 'найти X/Y от Z' нарушен — вариант использует проценты.",
    )
    assert out.pass_ is False
    assert len(out.missing_invariants) == 1
    assert out.score == 4


@pytest.mark.fast
def test_structural_judge_output_alias_pass() -> None:
    """Field 'pass' is aliased to 'pass_' for Python keyword avoidance."""
    # LLM returns {"pass": true, ...} — Pydantic maps it to pass_
    out = StructuralJudgeOutput.model_validate(
        {
            "pass": True,
            "missing_invariants": [],
            "extras": [],
            "score": 10,
            "reasoning": "OK",
        }
    )
    assert out.pass_ is True


# --- structural_judge module ----------------------------------------------

@pytest.mark.fast
def test_structural_judge_fake_backend_loads_fixture() -> None:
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
    out = structural_judge(
        analyzer_output=profile,
        variant_text="Найдите 2/5 от числа 80.",
        fixture_id="m01",
        variant_idx=0,
    )
    assert out.pass_ is True
    assert out.score == 10
    assert len(out.missing_invariants) == 0


def test_structural_judge_recorded_backend_replays_cassette() -> None:
    """LLM_BACKEND=recorded replays the cassette from tests/cassettes/.

    Not marked `fast` — it's deterministic but exercises the full
    render_messages → schema validation path.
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
                "формат: 'найти a/b от c', где a/b — правильная дробь, c — целое",
                "результат — целое число",
                "числа в диапазоне 0-100",
                "требуется два арифметических действия",
            ],
            numeric_range_class="int_0_100",
            solution_uniqueness="unique",
        )
        out = structural_judge(
            analyzer_output=profile,
            variant_text="Найдите 2/5 от числа 80.",
            fixture_id="m01",
            variant_idx=0,
        )
        assert out.pass_ is True
        assert out.score == 10
    finally:
        os.environ.pop("LLM_BACKEND", None)


@pytest.mark.fast
def test_structural_judge_gigachat_backend_calls_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LLM_BACKEND", "gigachat")
    seen: dict[str, object] = {}

    class StubGigaChatClient:
        def __init__(self, **kwargs):  # type: ignore[no-untyped-def]
            seen["init"] = kwargs

        def call(self, **kwargs):  # type: ignore[no-untyped-def]
            seen.update(kwargs)
            return StructuralJudgeOutput(
                pass_=True,
                missing_invariants=[],
                extras=[],
                score=10,
                reasoning="OK",
            )

    monkeypatch.setattr("apps.api.pipeline.judges.structural.GigaChatClient", StubGigaChatClient)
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

    out = structural_judge(
        analyzer_output=profile,
        variant_text="2+3=",
        fixture_id="m01",
        variant_idx=0,
    )

    assert out.pass_ is True
    assert seen["init"] == {"model": "GigaChat-2"}
    assert seen["prompt"] == "structural_judge"
    assert seen["variables"]["variant_text"] == "2+3="  # type: ignore[index]
