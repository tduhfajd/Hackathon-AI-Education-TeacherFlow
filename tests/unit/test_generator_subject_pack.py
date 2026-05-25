"""Generator subject pack and method-family prompt variables."""

from __future__ import annotations

import json

import pytest

from apps.api.pipeline.generator import _generator_variables
from apps.api.pipeline.schemas import AnalyzerOutput
from apps.api.subjects.generator_guidance import (
    format_subject_family_rules,
    resolve_method_family,
)


@pytest.mark.fast
def test_resolve_method_family_from_catalog_subject() -> None:
    assert resolve_method_family(subject="history", method_family=None) == "social_science"


@pytest.mark.fast
def test_format_subject_family_rules_includes_history_constraints() -> None:
    rules = format_subject_family_rules(subject="history", method_family="social_science")
    assert "эпоху" in rules or "дату" in rules
    assert "method_family=social_science" in rules


@pytest.mark.fast
def test_generator_variables_include_subject_pack_for_history() -> None:
    profile = AnalyzerOutput(
        subject="history",
        method_family="social_science",
        grade_level=6,
        steps=2,
        operations=["анализ источника"],
        bloom_level="analyze",
        lexical_complexity="B1",
        answer_form="текст",
        invariants=["работа с источником"],
    )
    vars_ = _generator_variables(
        task_text="По документу определите год события.",
        expected_answer="1917",
        profile=profile,
        n_variants=2,
        repair_notes=None,
        variation_types=None,
    )
    pack = json.loads(vars_["subject_pack_json"])
    assert pack["slug"] == "history"
    assert pack["method_family"] == "social_science"
    assert pack["grade_level"] == 6
    assert "subject_pack_json" in vars_
    assert "subject_family_rules" in vars_
    assert "social_science" in vars_["subject_family_rules"]


@pytest.mark.fast
def test_generator_variables_math_family_rules() -> None:
    profile = AnalyzerOutput(
        subject="math",
        method_family="math",
        steps=2,
        operations=["умножение"],
        bloom_level="apply",
        lexical_complexity="A2",
        answer_form="число",
        invariants=["дробь от числа"],
        numeric_range_class="int_0_100",
        solution_uniqueness="unique",
    )
    vars_ = _generator_variables(
        task_text="Найдите 1/2 от 40",
        expected_answer="20",
        profile=profile,
        n_variants=2,
        repair_notes=None,
        variation_types=None,
    )
    assert "LaTeX" in vars_["subject_family_rules"]
    assert vars_["subject_family_rules"]


@pytest.mark.fast
def test_generator_variables_biology_and_russian_language() -> None:
    for slug, family in (("biology", "natural_science"), ("russian_language", "language_native")):
        profile = AnalyzerOutput(
            subject=slug,
            method_family=family,
            grade_level=7,
            steps=2,
            operations=["анализ", "формулировка"],
            bloom_level="apply",
            lexical_complexity="B1",
            answer_form="текст",
            invariants=[f"задание по {slug}"],
        )
        vars_ = _generator_variables(
            task_text="Пример задания.",
            expected_answer="ответ",
            profile=profile,
            n_variants=2,
            repair_notes=None,
            variation_types=None,
        )
        pack = json.loads(vars_["subject_pack_json"])
        assert pack["slug"] == slug
        assert pack["method_family"] == family
        assert family in vars_["subject_family_rules"]
