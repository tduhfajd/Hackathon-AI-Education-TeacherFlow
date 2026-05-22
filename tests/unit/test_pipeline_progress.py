"""Pipeline progress step labels."""

from __future__ import annotations

import pytest

from apps.api.pipeline.progress import PIPELINE_STEPS, step_label


@pytest.mark.fast
def test_pipeline_steps_order() -> None:
    assert PIPELINE_STEPS == (
        "analyze",
        "generate",
        "variants_draft",
        "judge",
        "profile_check",
    )


@pytest.mark.fast
def test_step_label_russian() -> None:
    assert step_label("analyze") == "Анализирую задание…"
    assert step_label("profile_check") == "Сверяю профиль сложности…"
