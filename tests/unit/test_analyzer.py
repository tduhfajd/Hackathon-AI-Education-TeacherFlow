"""Analyzer tests — difficulty profile extraction.

Day 2 PR #11. Tests the analyzer module (which wraps LLM dispatch) and
the AnalyzerOutput schema validation (cross-axis rules for subject
extensions).

The live GigaChat call is NOT run in CI — that's what the cassette
is for. The cassette was recorded once via a manual live GigaChat run and
checked in. CI replays it with LLM_BACKEND=recorded.

Day 3 PR #13 added invariants[] to AnalyzerOutput for StructuralJudge.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from apps.api.pipeline.analyzer import analyze, get_fixture_task_text
from apps.api.pipeline.schemas import AnalyzerOutput


# --- schema validation ----------------------------------------------------

@pytest.mark.fast
def test_analyzer_output_math_requires_numeric_fields() -> None:
    """subject=math must have numeric_range_class and solution_uniqueness."""
    with pytest.raises(ValidationError, match="numeric_range_class"):
        AnalyzerOutput(
            subject="math",
            steps=2,
            operations=["умножение"],
            bloom_level="apply",
            lexical_complexity="A2",
            answer_form="число",
            invariants=["задача математическая"],
            # Missing: numeric_range_class, solution_uniqueness
        )


@pytest.mark.fast
def test_analyzer_output_math_strips_spurious_english_fields() -> None:
    """subject=math drops cefr_level / grammar_targets if the LLM set them."""
    out = AnalyzerOutput(
        subject="math",
        steps=2,
        operations=["умножение"],
        bloom_level="apply",
        lexical_complexity="A2",
        answer_form="число",
        invariants=["задача математическая"],
        numeric_range_class="int_0_100",
        solution_uniqueness="unique",
        cefr_level="A2",
        grammar_targets=["Present Simple"],
    )
    assert out.cefr_level is None
    assert out.grammar_targets is None


@pytest.mark.fast
def test_analyzer_output_english_requires_cefr_and_grammar() -> None:
    """subject=english must have cefr_level and grammar_targets."""
    with pytest.raises(ValidationError, match="cefr_level"):
        AnalyzerOutput(
            subject="english",
            steps=1,
            operations=["перевод"],
            bloom_level="apply",
            lexical_complexity="A2",
            answer_form="текст",
            invariants=["задача на перевод"],
            # Missing: cefr_level, grammar_targets
        )


@pytest.mark.fast
def test_analyzer_output_english_strips_spurious_math_fields() -> None:
    """subject=english drops numeric_range_class / solution_uniqueness if set."""
    out = AnalyzerOutput(
        subject="english",
        steps=1,
        operations=["перевод"],
        bloom_level="apply",
        lexical_complexity="A2",
        answer_form="текст",
        invariants=["задача на перевод"],
        cefr_level="A2",
        grammar_targets=["Conditionals I"],
        numeric_range_class="int_0_100",
        solution_uniqueness="unique",
    )
    assert out.numeric_range_class is None
    assert out.solution_uniqueness is None
    assert out.grammar_targets == ["Conditionals I"]


@pytest.mark.fast
def test_analyzer_output_unknown_strips_all_extensions() -> None:
    """subject=unknown nulls subject-specific fields from a confused LLM."""
    out = AnalyzerOutput(
        subject="unknown",
        steps=1,
        operations=["неизвестно"],
        bloom_level="apply",
        lexical_complexity="A2",
        answer_form="текст",
        invariants=["неопределённая задача"],
        numeric_range_class="int_0_100",
        cefr_level="A2",
        grammar_targets=["articles"],
    )
    assert out.numeric_range_class is None
    assert out.cefr_level is None
    assert out.grammar_targets is None


@pytest.mark.fast
def test_analyzer_output_requires_invariants() -> None:
    """invariants list must be non-empty — StructuralJudge needs them."""
    with pytest.raises(ValidationError, match="invariants"):
        AnalyzerOutput(
            subject="math",
            steps=2,
            operations=["умножение"],
            bloom_level="apply",
            lexical_complexity="A2",
            answer_form="число",
            invariants=[],
            numeric_range_class="int_0_100",
            solution_uniqueness="unique",
        )


@pytest.mark.fast
def test_analyzer_output_valid_math() -> None:
    """Valid math profile passes all cross-axis checks."""
    out = AnalyzerOutput(
        subject="math",
        steps=2,
        operations=["умножение", "деление"],
        bloom_level="apply",
        lexical_complexity="A2",
        answer_form="число",
        invariants=["задача на дроби", "формат: a/b от c"],
        numeric_range_class="int_0_100",
        solution_uniqueness="unique",
        cefr_level=None,
        grammar_targets=None,
    )
    assert out.subject == "math"
    assert out.steps == 2
    assert len(out.invariants) == 2


@pytest.mark.fast
def test_analyzer_output_valid_english() -> None:
    """Valid english profile passes all cross-axis checks."""
    out = AnalyzerOutput(
        subject="english",
        steps=1,
        operations=["перевод"],
        bloom_level="apply",
        lexical_complexity="B1",
        answer_form="текст",
        invariants=["задача на перевод", "одно предложение в Present Simple"],
        cefr_level="B1",
        grammar_targets=["Present Simple", "Past Simple"],
        numeric_range_class=None,
        solution_uniqueness=None,
    )
    assert out.subject == "english"
    assert out.cefr_level == "B1"


# --- analyzer module ------------------------------------------------------

@pytest.mark.fast
def test_analyze_fake_backend_loads_fixture() -> None:
    """LLM_BACKEND=fake (default) loads the canned fixture and strips _meta."""
    out = analyze(task_text="ignored by fake backend", fixture_id="m01")
    assert out.subject == "math"
    assert out.steps == 2
    assert out.operations == ["умножение", "деление"]
    assert len(out.invariants) >= 1


@pytest.mark.fast
def test_get_fixture_task_text_m01() -> None:
    """Fixture m01 has _meta.task_text for live runs."""
    text = get_fixture_task_text("m01")
    assert "Найдите 3/4 от числа 60" in text


def test_analyze_recorded_backend_replays_cassette() -> None:
    """LLM_BACKEND=recorded replays the cassette from tests/cassettes/.

    Not marked `fast` — it's deterministic but exercises the full
    render_messages → schema validation path, which is slightly heavier
    than the fake fixture load.
    """
    import os

    os.environ["LLM_BACKEND"] = "recorded"
    try:
        out = analyze(task_text="ignored by recorded backend", fixture_id="m01")
        assert out.subject == "math"
        assert out.steps == 2
        assert "умножение" in out.operations or "деление" in out.operations
        assert len(out.invariants) >= 1
    finally:
        os.environ.pop("LLM_BACKEND", None)


@pytest.mark.fast
def test_analyze_gigachat_backend_calls_client_with_task_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """LLM_BACKEND=gigachat uses the live client path, not fixtures."""
    monkeypatch.setenv("LLM_BACKEND", "gigachat")
    seen: dict[str, object] = {}

    class StubGigaChatClient:
        def __init__(self, **kwargs):  # type: ignore[no-untyped-def]
            seen["init"] = kwargs

        def call(self, **kwargs):  # type: ignore[no-untyped-def]
            seen.update(kwargs)
            return AnalyzerOutput(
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

    monkeypatch.setattr("apps.api.pipeline.analyzer.GigaChatClient", StubGigaChatClient)

    out = analyze(task_text="2+2=", fixture_id="m01")

    assert out.subject == "math"
    assert seen["init"] == {"model": "GigaChat-2-Pro"}
    assert seen["prompt"] == "analyzer"
    assert seen["variables"] == {"task_text": "2+2="}
