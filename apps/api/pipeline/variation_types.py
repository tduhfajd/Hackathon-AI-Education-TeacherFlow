"""Variation strategy selection — numbers / context / synonyms + extended axes."""

from __future__ import annotations

from typing import Any, Literal

VariationType = Literal[
    "numbers",
    "context",
    "synonyms",
    "order",
    "units_names",
    "step_reorder",
]

VALID_VARIATION_TYPES: frozenset[str] = frozenset(
    {"numbers", "context", "synonyms", "order", "units_names", "step_reorder"}
)
DEFAULT_VARIATION_TYPES: list[VariationType] = [
    "numbers",
    "context",
    "synonyms",
]

_PROMPT_LABELS: dict[str, str] = {
    "numbers": (
        "Замена числовых данных — другие числа и ответ, тот же порядок величин "
        "и тип операций (не уходи в другой numeric_range_class)."
    ),
    "context": (
        "Замена контекста сюжета — другие имена, предметы, обстановка; структура "
        "и число шагов решения сохраняются."
    ),
    "synonyms": (
        "Синонимическая перефразировка неключевых формулировок — сохрани "
        "термины, инварианты и смысл задания."
    ),
    "order": (
        "Изменение порядка подпунктов или условий внутри задания — те же смысловые "
        "блоки, другая последовательность изложения."
    ),
    "units_names": (
        "Замена имён собственных, единиц измерения и названий предметов при "
        "сохранении математической/языковой структуры."
    ),
    "step_reorder": (
        "Переупорядочивание шагов решения в формулировке (не добавляя новых шагов) — "
        "сохрани steps из профиля, измени подачу."
    ),
}


def normalize_variation_types(raw: Any) -> list[VariationType]:
    """Return a sorted unique list of allowed variation types."""
    if raw is None:
        return list(DEFAULT_VARIATION_TYPES)
    if not isinstance(raw, list) or not raw:
        return list(DEFAULT_VARIATION_TYPES)

    seen: set[str] = set()
    out: list[VariationType] = []
    for item in raw:
        key = str(item).strip().lower()
        if key not in VALID_VARIATION_TYPES or key in seen:
            continue
        seen.add(key)
        out.append(key)  # type: ignore[arg-type]

    return out if out else list(DEFAULT_VARIATION_TYPES)


def format_variation_types_for_prompt(
    types: list[str],
    *,
    locked_fragments: list[str] | None = None,
) -> str:
    """Human-readable strategy block for the generator prompt."""
    normalized = normalize_variation_types(types)
    if set(normalized) == set(DEFAULT_VARIATION_TYPES):
        body = (
            "Применяй все три базовые стратегии вариации: числа, контекст и синонимы — "
            "комбинируй их в каждом варианте, где это уместно."
        )
    else:
        lines = ["Используй только выбранные учителем стратегии вариации:"]
        for key in sorted(normalized):
            lines.append(f"- {_PROMPT_LABELS[key]}")
        body = "\n".join(lines)
    if locked_fragments:
        body += (
            "\n\nЕсли заданы зафиксированные фрагменты условия — не перефразируй их "
            "(в том числе стратегией «синонимы»); меняй только остальной текст."
        )
    return body
