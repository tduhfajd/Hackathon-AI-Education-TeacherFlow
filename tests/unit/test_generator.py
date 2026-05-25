"""Generator tests — N-variant generation from reference task.

Day 3 PR #12. Tests the generator module (LLM dispatch) and the
GeneratorOutput schema validation (structural checks: unique indices,
contiguous 0..N-1 range, no empty text/answer).

Semantic quality (same difficulty? answer differs? language preserved?)
is the judges' job — generator output that passes schema validation may
still get failed by the judges and that's normal.
"""

from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from apps.api.config import get_settings
from apps.api.pipeline.generator import (
    _generator_max_tokens,
    format_repair_notes,
    generate,
    generate_single,
)
from apps.api.pipeline.schemas import (
    AnalyzerOutput,
    GeneratedVariant,
    GeneratorOutput,
    VotingDecision,
)


# --- schema validation ----------------------------------------------------

@pytest.mark.fast
def test_generator_output_requires_2_to_10_variants() -> None:
    """Plan §1.2 caps N at 10; minimum 2 for meaningful comparison."""
    with pytest.raises(ValidationError):
        GeneratorOutput(variants=[])

    with pytest.raises(ValidationError):
        GeneratorOutput(variants=[GeneratedVariant(idx=0, text="x", answer="1")])

    # 2 is OK
    out = GeneratorOutput(
        variants=[
            GeneratedVariant(idx=0, text="x", answer="1"),
            GeneratedVariant(idx=1, text="y", answer="2"),
        ]
    )
    assert len(out.variants) == 2

    # 11 is too many
    with pytest.raises(ValidationError):
        GeneratorOutput(
            variants=[GeneratedVariant(idx=i, text=f"v{i}", answer=str(i)) for i in range(11)]
        )


@pytest.mark.fast
def test_generator_output_rejects_duplicate_idx() -> None:
    """Duplicate idx signals LLM confusion — reject at schema level."""
    with pytest.raises(ValidationError, match="duplicate idx"):
        GeneratorOutput(
            variants=[
                GeneratedVariant(idx=0, text="x", answer="1"),
                GeneratedVariant(idx=0, text="y", answer="2"),
            ]
        )


@pytest.mark.fast
def test_generator_output_requires_contiguous_indices() -> None:
    """Indices must be 0..N-1 with no gaps — anything else is LLM confusion."""
    with pytest.raises(ValidationError, match="must be 0..2"):
        GeneratorOutput(
            variants=[
                GeneratedVariant(idx=0, text="x", answer="1"),
                GeneratedVariant(idx=1, text="y", answer="2"),
                GeneratedVariant(idx=5, text="z", answer="3"),  # gap
            ]
        )


@pytest.mark.fast
def test_generator_output_valid() -> None:
    """Valid 3-variant output passes all checks."""
    out = GeneratorOutput(
        variants=[
            GeneratedVariant(idx=0, text="Найдите 2/5 от числа 80.", answer="32"),
            GeneratedVariant(idx=1, text="Найдите 3/8 от числа 56.", answer="21"),
            GeneratedVariant(idx=2, text="Найдите 5/6 от числа 42.", answer="35"),
        ]
    )
    assert len(out.variants) == 3
    assert out.variants[0].idx == 0
    assert out.variants[2].answer == "35"


# --- generator module -----------------------------------------------------

@pytest.mark.fast
def test_format_repair_notes_empty_on_first_pass() -> None:
    variants = GeneratorOutput(
        variants=[
            GeneratedVariant(idx=0, text="a", answer="1"),
            GeneratedVariant(idx=1, text="b", answer="2"),
        ]
    )
    notes = format_repair_notes([], variants)
    assert "первичная генерация" in notes


@pytest.mark.fast
def test_format_repair_notes_lists_failed_variants() -> None:
    variants = GeneratorOutput(
        variants=[
            GeneratedVariant(idx=0, text="Найдите 2/5 от 80.", answer="32"),
            GeneratedVariant(idx=1, text="Найдите 3/8 от 56.", answer="21"),
        ]
    )
    decisions = [
        VotingDecision(variant_idx=0, decision="keep", pass_count=3, reasons=[]),
        VotingDecision(
            variant_idx=1,
            decision="repair",
            pass_count=1,
            reasons=["difficulty: delta=2 — harder", "profile: bloom_level delta=2"],
        ),
    ]
    notes = format_repair_notes(decisions, variants)
    assert "Вариант 1" in notes
    assert "Найдите 3/8 от 56." in notes
    assert "difficulty: delta=2" in notes
    assert "profile: bloom_level" in notes


@pytest.mark.fast
def test_generate_rejects_n_variants_out_of_range() -> None:
    """n_variants must be in [2, 10] — reject before LLM call."""
    profile = AnalyzerOutput(
        subject="math",
        steps=2,
        operations=["умножение"],
        bloom_level="apply",
        lexical_complexity="A2",
        answer_form="число",
        invariants=["задача на дроби"],
        numeric_range_class="int_0_100",
        solution_uniqueness="unique",
    )
    with pytest.raises(ValueError, match="n_variants must be in"):
        generate(
            task_text="x",
            expected_answer="1",
            profile=profile,
            n_variants=1,
            fixture_id="m01",
        )


@pytest.mark.fast
def test_generate_fake_backend_loads_fixture() -> None:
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
    out = generate(
        task_text="Найдите 3/4 от числа 60.",
        expected_answer="45",
        profile=profile,
        n_variants=3,
        fixture_id="m01",
    )
    assert len(out.variants) == 3
    assert out.variants[0].answer == "32"
    assert out.variants[1].answer == "21"
    assert out.variants[2].answer == "35"
    for v in out.variants:
        assert v.profile is not None
        assert v.profile.steps == 2
        assert v.profile.bloom_level == "apply"


def test_generate_recorded_backend_replays_cassette() -> None:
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
            invariants=["задача на дроби", "формат: a/b от c"],
            numeric_range_class="int_0_100",
            solution_uniqueness="unique",
        )
        out = generate(
            task_text="Найдите 3/4 от числа 60.",
            expected_answer="45",
            profile=profile,
            n_variants=3,
            fixture_id="m01",
        )
        assert len(out.variants) == 3
        # Cassette was recorded from a live GigaChat run — should match
        # the fake fixture (they're the same data).
        assert out.variants[0].answer == "32"
    finally:
        os.environ.pop("LLM_BACKEND", None)


@pytest.mark.fast
def test_generate_gigachat_backend_calls_client_with_prompt_variables(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """LLM_BACKEND=gigachat uses the same prompt contract as recorded cassettes."""
    monkeypatch.setenv("LLM_BACKEND", "gigachat")
    seen: dict[str, object] = {}

    class StubGigaChatClient:
        def __init__(self, **kwargs):  # type: ignore[no-untyped-def]
            seen["init"] = kwargs

        def call(self, **kwargs):  # type: ignore[no-untyped-def]
            seen.update(kwargs)
            return GeneratorOutput(
                variants=[
                    GeneratedVariant(idx=0, text="1+1=", answer="2"),
                    GeneratedVariant(idx=1, text="2+2=", answer="4"),
                ]
            )

    monkeypatch.setattr("apps.api.pipeline.generator.GigaChatClient", StubGigaChatClient)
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

    out = generate(
        task_text="3+3=",
        expected_answer="6",
        profile=profile,
        n_variants=2,
        fixture_id="m01",
    )

    assert len(out.variants) == 2
    assert seen["init"] == {"model": "GigaChat-2-Pro"}
    assert seen["prompt"] == "generator"
    assert seen["fixture_id"] == "m01_n2"
    assert seen["variables"]["task_text"] == "3+3="  # type: ignore[index]
    assert seen["variables"]["expected_answer"] == "6"  # type: ignore[index]
    assert "первичная генерация" in seen["variables"]["repair_notes"]  # type: ignore[index]
    assert "три базовые стратегии" in seen["variables"]["variation_types"]  # type: ignore[index]
    pack = json.loads(seen["variables"]["subject_pack_json"])  # type: ignore[index]
    assert pack["slug"] == "math"
    assert "subject_family_rules" in seen["variables"]  # type: ignore[operator]


@pytest.mark.fast
def test_generate_gigachat_passes_custom_repair_notes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LLM_BACKEND", "gigachat")
    seen: dict[str, object] = {}

    class StubGigaChatClient:
        def __init__(self, **kwargs):  # type: ignore[no-untyped-def]
            pass

        def call(self, **kwargs):  # type: ignore[no-untyped-def]
            seen.update(kwargs)
            return GeneratorOutput(
                variants=[
                    GeneratedVariant(idx=0, text="a", answer="1"),
                    GeneratedVariant(idx=1, text="b", answer="2"),
                ]
            )

    monkeypatch.setattr("apps.api.pipeline.generator.GigaChatClient", StubGigaChatClient)
    profile = AnalyzerOutput(
        subject="math",
        steps=1,
        operations=["сложение"],
        bloom_level="apply",
        lexical_complexity="A1",
        answer_form="число",
        invariants=["пример"],
        numeric_range_class="int_0_100",
        solution_uniqueness="unique",
    )
    custom_notes = "### Вариант 0\n- structural: fail"

    generate(
        task_text="x",
        expected_answer="1",
        profile=profile,
        n_variants=2,
        fixture_id="m01",
        repair_notes=custom_notes,
    )
    assert seen["variables"]["repair_notes"] == custom_notes  # type: ignore[index]


# --- generate_single (Day 6) ------------------------------------------------

@pytest.mark.fast
def test_generate_single_fake_backend() -> None:
    """generate_single extracts one variant from existing multi-variant fixture."""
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
    v = generate_single(
        task_text="Найдите 3/4 от числа 60.",
        expected_answer="45",
        profile=profile,
        variant_idx=1,
        fixture_id="m01",
    )
    assert isinstance(v, GeneratedVariant)
    assert v.idx == 1
    assert v.text
    assert v.answer


@pytest.mark.fast
def test_generate_single_preserves_target_idx() -> None:
    """The returned variant's idx matches the requested target_idx."""
    profile = AnalyzerOutput(
        subject="math",
        steps=2,
        operations=["умножение"],
        bloom_level="apply",
        lexical_complexity="A2",
        answer_form="число",
        invariants=["задача на дроби"],
        numeric_range_class="int_0_100",
        solution_uniqueness="unique",
    )
    for target in (0, 1, 2):
        v = generate_single(
            task_text="x",
            expected_answer="1",
            profile=profile,
            variant_idx=target,
            fixture_id="m01",
        )
        assert v.idx == target


@pytest.mark.fast
def test_generator_max_tokens_scales_with_n(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIGACHAT_MAX_TOKENS_GENERATOR", "16384")
    get_settings.cache_clear()
    try:
        assert _generator_max_tokens(2) == 4096  # min 4096, scaled 3800
        assert _generator_max_tokens(6) == 9000
        assert _generator_max_tokens(10) == 14200
    finally:
        get_settings.cache_clear()


@pytest.mark.fast
def test_generator_max_tokens_respects_env_cap(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIGACHAT_MAX_TOKENS_GENERATOR", "8192")
    get_settings.cache_clear()
    try:
        assert _generator_max_tokens(10) == 8192
    finally:
        get_settings.cache_clear()
