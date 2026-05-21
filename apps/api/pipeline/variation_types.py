"""Variation strategy selection — numbers / context / synonyms (research §2.3).

Stored on ``variant_sets.params_json["variation_types"]`` and passed to the
generator prompt so the teacher controls which transformation axes the LLM
should apply.
"""

from __future__ import annotations

from typing import Any, Literal

VariationType = Literal["numbers", "context", "synonyms"]

VALID_VARIATION_TYPES: frozenset[str] = frozenset({"numbers", "context", "synonyms"})
DEFAULT_VARIATION_TYPES: list[VariationType] = ["numbers", "context", "synonyms"]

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
}


def normalize_variation_types(raw: Any) -> list[VariationType]:
    """Return a sorted unique list of allowed variation types.

    Missing, null, or invalid input falls back to all three strategies so
    legacy clients keep current behaviour.
    """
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


def format_variation_types_for_prompt(types: list[str]) -> str:
    """Human-readable strategy block for the generator prompt."""
    normalized = normalize_variation_types(types)
    if set(normalized) == set(DEFAULT_VARIATION_TYPES):
        return (
            "Применяй все три стратегии вариации: числа, контекст и синонимы — "
            "комбинируй их в каждом варианте, где это уместно."
        )
    lines = ["Используй только выбранные учителем стратегии вариации:"]
    for key in sorted(normalized):
        lines.append(f"- {_PROMPT_LABELS[key]}")
    return "\n".join(lines)
