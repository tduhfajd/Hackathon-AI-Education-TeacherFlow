"""Template numbers path — zero LLM generation (plan P4-A)."""

from __future__ import annotations

import pytest

from apps.api.pipeline.schemas import AnalyzerOutput
from apps.api.pipeline.template_numbers import try_template_generate


@pytest.mark.fast
def test_template_fraction_of_number_produces_n_variants() -> None:
    profile = AnalyzerOutput(
        subject="math",
        steps=2,
        operations=["умножение", "деление"],
        bloom_level="apply",
        lexical_complexity="A2",
        answer_form="число",
        invariants=["задача на дроби"],
        numeric_range_class="int_0_100",
        solution_uniqueness="unique",
    )
    out = try_template_generate(
        task_text="Найдите 3/4 от числа 60.",
        profile=profile,
        n_variants=5,
        variation_types=["numbers"],
    )
    assert out is not None
    assert len(out.variants) == 5
    answers = {v.answer for v in out.variants}
    assert len(answers) == 5
    assert all(v.profile is not None for v in out.variants)


@pytest.mark.fast
def test_template_linear_equation_produces_unique_answers() -> None:
    profile = AnalyzerOutput(
        subject="math",
        steps=2,
        operations=["уравнение", "деление"],
        bloom_level="apply",
        lexical_complexity="A2",
        answer_form="число",
        invariants=["линейное уравнение"],
        numeric_range_class="int_0_100",
        solution_uniqueness="unique",
    )
    out = try_template_generate(
        task_text="Решите уравнение: 3x + 7 = 22.",
        profile=profile,
        n_variants=3,
        variation_types=["numbers"],
    )
    assert out is not None
    assert len(out.variants) == 3
    answers = {v.answer for v in out.variants}
    assert len(answers) == 3
    assert all("x +" in v.text for v in out.variants)


@pytest.mark.fast
def test_template_skipped_when_multiple_strategies() -> None:
    profile = AnalyzerOutput(
        subject="math",
        steps=2,
        operations=["умножение"],
        bloom_level="apply",
        lexical_complexity="A2",
        answer_form="число",
        invariants=["x"],
        numeric_range_class="int_0_100",
        solution_uniqueness="unique",
    )
    assert (
        try_template_generate(
            task_text="Найдите 3/4 от числа 60.",
            profile=profile,
            n_variants=3,
            variation_types=["numbers", "context"],
        )
        is None
    )
