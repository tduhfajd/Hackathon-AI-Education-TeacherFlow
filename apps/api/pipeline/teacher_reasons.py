"""Teacher-facing Russian strings for verdict reasons (UI + repair notes)."""

from __future__ import annotations


def join_list(items: list[str] | set[str]) -> str:
    if not items:
        return "—"
    return ", ".join(sorted(items))


def steps_exceedance(
    *, ref_steps: int, var_steps: int, delta: int, limit: int
) -> str:
    return (
        f"Число шагов решения: в эталоне {ref_steps}, в варианте {var_steps} "
        f"(допуск — не больше {limit} шага от эталона)."
    )


def operations_exceedance(
    *, ref_ops: set[str], var_ops: set[str], delta: int, limit: int
) -> str:
    return (
        f"Типы учебных действий разошлись: в эталоне — {join_list(ref_ops)}; "
        f"в варианте — {join_list(var_ops)}."
    )


def bloom_exceedance(*, ref: str, var: str) -> str:
    return (
        f"Уровень мышления (Bloom): в эталоне «{ref}», в варианте «{var}» — "
        "слишком большой разрыв."
    )


def answer_form_exceedance(*, ref: str, var: str) -> str:
    return f"Формат ответа: эталон «{ref}», вариант «{var}»."


def lexical_cefr_exceedance(*, ref: str, var: str) -> str:
    return f"Лексическая сложность (CEFR): эталон {ref}, вариант {var}."


def cefr_level_exceedance(*, ref: str, var: str) -> str:
    return f"Уровень языка (CEFR): в эталоне {ref}, в варианте {var}."


def grammar_extra_exceedance(*, extra: set[str]) -> str:
    return f"В варианте появились лишние грамматические темы: {join_list(extra)}."


def grammar_drift_exceedance(*, sym: int) -> str:
    return (
        f"Набор грамматических тем сильно отличается от эталона "
        f"({sym} расхождений)."
    )


def field_mismatch_exceedance(*, label: str, ref: str, var: str) -> str:
    labels = {
        "numeric_range_class": "Диапазон чисел",
        "solution_uniqueness": "Уникальность решения",
    }
    name = labels.get(label, label)
    return f"{name}: эталон «{ref}», вариант «{var}»."


def structural_reason(*, missing_count: int, reasoning: str) -> str:
    if missing_count:
        return (
            f"Структура: не хватает обязательных элементов ({missing_count}). "
            f"{reasoning}"
        )
    return f"Структура: {reasoning}"


def difficulty_reason(*, delta: int, reasoning: str) -> str:
    if delta > 0:
        hint = f"вариант сложнее эталона (оценка +{delta})"
    elif delta < 0:
        hint = f"вариант проще эталона (оценка {delta})"
    else:
        hint = "сложность на грани допуска"
    return f"Сложность: {hint}. {reasoning}"


def semantic_reason(*, reasoning: str) -> str:
    return f"Уникальность: {reasoning}"
