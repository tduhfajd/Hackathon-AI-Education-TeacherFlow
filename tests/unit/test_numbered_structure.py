"""Numbered task item count — structure gate and voting overlay."""

from __future__ import annotations

import pytest

from apps.api.pipeline.cheap_gates import (
    apply_numbered_structural_overlay,
    check_numbered_item_count,
)
from apps.api.pipeline.schemas import (
    DifficultyJudgeOutput,
    GeneratedVariant,
    GeneratorOutput,
    SemanticJudgeOutput,
    StructuralJudgeOutput,
)
from apps.api.pipeline.worksheet_strip import count_numbered_task_items
from apps.api.pipeline.voting import vote_on_variant

_REFERENCE = """\
1) Решите уравнение $$x^2 - 7x + 12 = 0$$. Запишите оба корня.
2) Для уравнения $$2x^2 - 3x + 1 = 0$$ вычислите дискриминант.
"""

_ONE_TASK_VARIANT = (
    "Рассчитайте дискриминант уравнения $5x^2 - 6x + 1 = 0$ "
    "и определите количество корней."
)

_TWO_TASKS_PLAIN = (
    "1) Найдите корни уравнения $x^2 - 5x + 6 = 0$.\n"
    "2) Вычислите дискриминант уравнения $4x^2 - 5x + 1 = 0$."
)

_MC_REFERENCE = """\
К какой группе живых организмов относится шампиньон?
1) Растения  2) Животные  3) Грибы  4) Бактерии
"""

_MC_VARIANT_MULTILINE = """\
К какой группе относится дрожжевой грибок?
1) Растения
2) Животные
3) Грибы
4) Бактерии
"""


@pytest.mark.fast
def test_count_numbered_task_items_reference() -> None:
    assert count_numbered_task_items(_REFERENCE) == 2


@pytest.mark.fast
def test_count_numbered_task_items_single_paragraph() -> None:
    assert count_numbered_task_items(_ONE_TASK_VARIANT) == 0


@pytest.mark.fast
def test_check_numbered_item_count_detects_mismatch() -> None:
    variants = GeneratorOutput(
        variants=[
            GeneratedVariant(idx=0, text=_TWO_TASKS_PLAIN, answer="a"),
            GeneratedVariant(idx=1, text=_ONE_TASK_VARIANT, answer="b"),
        ]
    )
    verdict = check_numbered_item_count(_REFERENCE, variants)
    assert not verdict.passed
    assert "ожидается 2" in verdict.detail


@pytest.mark.fast
def test_apply_numbered_structural_overlay_fails_single_task() -> None:
    variants = GeneratorOutput(
        variants=[
            GeneratedVariant(idx=0, text=_ONE_TASK_VARIANT, answer="1"),
            GeneratedVariant(idx=1, text=_TWO_TASKS_PLAIN, answer="2"),
        ]
    )
    prior_ok = StructuralJudgeOutput(
        pass_=True,
        missing_invariants=[],
        extras=[],
        score=10,
        reasoning="ok",
    )
    out = apply_numbered_structural_overlay(
        reference_text=_REFERENCE,
        variants=variants,
        structural=[prior_ok, prior_ok],
    )
    assert not out[0].pass_
    assert out[0].score == 0
    assert out[1].pass_


@pytest.mark.fast
def test_numbered_overlay_skips_single_question_multiple_choice() -> None:
    """Answer-choice numbering must not be treated as a multi-task worksheet."""
    variants = GeneratorOutput(
        variants=[
            GeneratedVariant(idx=0, text=_MC_VARIANT_MULTILINE, answer="3"),
            GeneratedVariant(idx=1, text=_MC_VARIANT_MULTILINE, answer="3"),
        ]
    )
    prior_ok = StructuralJudgeOutput(
        pass_=True,
        missing_invariants=[],
        extras=[],
        score=10,
        reasoning="ok",
    )
    out = apply_numbered_structural_overlay(
        reference_text=_MC_REFERENCE,
        variants=variants,
        structural=[prior_ok, prior_ok],
    )
    assert out[0].pass_
    assert out[1].pass_
    assert check_numbered_item_count(_MC_REFERENCE, variants).passed


@pytest.mark.fast
def test_numbered_overlay_triggers_repair_vote() -> None:
    variants = GeneratorOutput(
        variants=[
            GeneratedVariant(idx=0, text=_ONE_TASK_VARIANT, answer="1"),
            GeneratedVariant(idx=1, text=_TWO_TASKS_PLAIN, answer="2"),
        ]
    )
    llm_ok = StructuralJudgeOutput(
        pass_=True,
        missing_invariants=[],
        extras=[],
        score=10,
        reasoning="llm ok",
    )
    structural = apply_numbered_structural_overlay(
        reference_text=_REFERENCE,
        variants=variants,
        structural=[llm_ok, llm_ok],
    )[0]
    decision = vote_on_variant(
        variant_idx=0,
        structural=structural,
        difficulty=DifficultyJudgeOutput(
            delta_estimate=0,
            pass_=True,
            score=10,
            reasoning="ok",
        ),
        semantic=SemanticJudgeOutput(
            duplicate_pairs=[],
            answer_collisions=[],
            trivial_copies=[],
            pass_=True,
            score=10,
            reasoning="ok",
        ),
    )
    assert decision.decision == "repair"
