"""Teacher-controlled generation params stored in ``variant_sets.params_json``."""

from __future__ import annotations

from typing import Any, Literal

NumberRangeKind = Literal["int", "decimal", "fraction"]


def normalize_locked_fragments(raw: Any) -> list[str]:
    if raw is None:
        return []
    if not isinstance(raw, list):
        return []
    out: list[str] = []
    for item in raw:
        text = str(item).strip()
        if not text or text in out:
            continue
        out.append(text[:500])
        if len(out) >= 20:
            break
    return out


def normalize_number_range(raw: Any) -> dict[str, Any] | None:
    if raw is None or not isinstance(raw, dict):
        return None
    kind = str(raw.get("kind", "int")).strip().lower()
    if kind not in ("int", "decimal", "fraction"):
        kind = "int"
    out: dict[str, Any] = {"kind": kind}
    for key in ("min", "max"):
        val = raw.get(key)
        if val is None or val == "":
            continue
        try:
            out[key] = float(val)
        except (TypeError, ValueError):
            continue
    if "min" in out and "max" in out and out["min"] > out["max"]:
        out["min"], out["max"] = out["max"], out["min"]
    if not out.keys() - {"kind"}:
        return {"kind": kind}
    return out


def format_locked_fragments_for_prompt(fragments: list[str]) -> str:
    if not fragments:
        return "Нет жёстко зафиксированных фрагментов — можно менять любые части условия, кроме инвариантов профиля."
    lines = [
        "Учитель запретил менять следующие фрагменты условия.",
        "В **каждом** варианте они должны встречаться **дословно** (те же слова, знаки препинания и порядок).",
        "Стратегия «синонимы» и любая перефразировка **не применяются** к этим фрагментам — они важнее стратегий вариации.",
        "Зафиксированные фрагменты:"
    ]
    for frag in fragments:
        lines.append(f'- «{frag}»')
    return "\n".join(lines)


def format_number_range_for_prompt(number_range: dict[str, Any] | None) -> str:
    if not number_range:
        return "Диапазон чисел не задан — подбирай значения в том же порядке величин, что и в эталоне."
    kind = number_range.get("kind", "int")
    kind_ru = {
        "int": "целые",
        "decimal": "десятичные",
        "fraction": "дроби",
    }.get(kind, "числа")
    parts = [f"Используй {kind_ru} в указанном диапазоне:"]
    if "min" in number_range:
        parts.append(f"минимум {number_range['min']}")
    if "max" in number_range:
        parts.append(f"максимум {number_range['max']}")
    return " ".join(parts) + "."
