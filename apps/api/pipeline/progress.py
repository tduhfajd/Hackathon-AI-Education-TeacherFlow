"""Pipeline progress step IDs — shared by orchestrator, job runner, and jobs API."""

from __future__ import annotations

from typing import Final

# Ordered high-level phases shown in the UI during full generation.
PIPELINE_STEPS: Final[tuple[str, ...]] = (
    "analyze",
    "generate",
    "variants_draft",
    "judge",
    "profile_check",
)

# Extra phases (repair loop, persist) — shown when active, not in the main rail.
EXTRA_STEPS: Final[tuple[str, ...]] = ("repair", "save", "regenerate")

STEP_LABELS: Final[dict[str, str]] = {
    "analyze": "Анализирую задание…",
    "generate": "Генерирую варианты…",
    "variants_draft": "Проверяю качество вариантов…",
    "judge": "Проверяю судьями…",
    "profile_check": "Сверяю профиль сложности…",
    "repair": "Исправляю варианты…",
    "save": "Сохраняю результат…",
    "regenerate": "Перегенерация варианта…",
}


def step_label(step: str | None) -> str | None:
    if not step:
        return None
    return STEP_LABELS.get(step, step)
