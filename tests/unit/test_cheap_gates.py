"""Unit tests for deterministic cheap gates (plan P1-C)."""

from __future__ import annotations

import pytest

from apps.api.pipeline.cheap_gates import (
    check_answer_collisions,
    normalize_answer,
    run_cheap_gates,
)
from apps.api.pipeline.schemas import AnalyzerOutput, GeneratedVariant, GeneratorOutput


@pytest.mark.fast
def test_normalize_answer_fractions() -> None:
    assert normalize_answer("3/4") == normalize_answer("3 / 4")


@pytest.mark.fast
def test_answer_collision_detects_duplicates() -> None:
    variants = GeneratorOutput(
        variants=[
            GeneratedVariant(idx=0, text="A", answer="10"),
            GeneratedVariant(idx=1, text="B", answer="10"),
        ]
    )
    verdict = check_answer_collisions(variants)
    assert not verdict.passed


@pytest.mark.fast
def test_answer_collision_ignored_for_choice_form() -> None:
    profile = AnalyzerOutput(
        subject="english",
        steps=1,
        operations=["articles"],
        bloom_level="apply",
        lexical_complexity="A2",
        answer_form="выбор",
        invariants=["choose article"],
        cefr_level="A2",
        grammar_targets=["articles"],
    )
    variants = GeneratorOutput(
        variants=[
            GeneratedVariant(idx=0, text="Choose a/an/the. I saw ___ elephant.", answer="an"),
            GeneratedVariant(idx=1, text="Choose a/an/the. She bought ___ apple.", answer="an"),
        ]
    )
    assert check_answer_collisions(variants, profile=profile).passed


@pytest.mark.fast
def test_answer_collision_ignored_for_genre_open_form() -> None:
    profile = AnalyzerOutput(
        subject="literature",
        steps=1,
        operations=["жанр", "стихотворение"],
        bloom_level="understand",
        lexical_complexity="A2",
        answer_form="текст",
        invariants=["жанр лирики"],
    )
    variants = GeneratorOutput(
        variants=[
            GeneratedVariant(idx=0, text="Признаки лирики: чувства, природа.", answer="лирика"),
            GeneratedVariant(idx=1, text="Настроение, нет сюжета.", answer="лирика"),
        ]
    )
    assert check_answer_collisions(variants, profile=profile).passed


@pytest.mark.fast
def test_cheap_gates_all_pass_on_distinct_answers() -> None:
    profile = AnalyzerOutput(
        subject="math",
        steps=2,
        operations=["умножение"],
        bloom_level="apply",
        lexical_complexity="A2",
        answer_form="число",
        invariants=["найдите"],
        numeric_range_class="int_0_100",
        solution_uniqueness="unique",
    )
    variants = GeneratorOutput(
        variants=[
            GeneratedVariant(idx=0, text="Найдите 1/2 от 40", answer="20"),
            GeneratedVariant(idx=1, text="Найдите 1/3 от 90", answer="30"),
        ]
    )
    report = run_cheap_gates(profile=profile, variants=variants)
    assert report.all_passed
    assert not report.needs_semantic_llm()
