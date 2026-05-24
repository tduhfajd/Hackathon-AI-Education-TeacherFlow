"""Export payload shaping — fast unit tests."""

import pytest

from apps.api.db.models import Task, Variant, VariantSet
from apps.api.exports.payload import build_variant_set_export_payload


def _fake_set() -> tuple[Task, VariantSet]:
    task = Task(
        id=1,
        user_id=1,
        title="Дроби",
        subject="math",
        source_type="text",
        original_text="plain",
    )
    vs = VariantSet(
        id=10,
        task_id=1,
        n_variants=2,
        params_json={},
        policy_name="math",
        policy_version="1.0",
        prompt_versions_json={},
        status="ok",
    )
    vs.variants = [
        Variant(
            variant_set_id=10,
            idx=0,
            content="A1",
            judge_results_json={
                "difficulty": {"delta_estimate": 0, "pass": True},
            },
        ),
        Variant(
            variant_set_id=10,
            idx=1,
            content="B2",
            judge_results_json={
                "difficulty": {"delta_estimate": 1, "pass": True},
            },
        ),
    ]
    return task, vs


@pytest.mark.fast
def test_single_variant_payload_filters_rows() -> None:
    task, vs = _fake_set()
    payload = build_variant_set_export_payload(
        task, vs, variant_idx=1, include_answers=False
    )
    assert len(payload["variants"]) == 1
    assert payload["variants"][0]["idx"] == 2


@pytest.mark.fast
def test_answers_only_keeps_all_variants_for_answer_block() -> None:
    task, vs = _fake_set()
    payload = build_variant_set_export_payload(
        task, vs, answers_only=True, include_answers=False
    )
    assert payload["answers_only"] is True
    assert len(payload["variants"]) == 2


@pytest.mark.fast
def test_export_payload_includes_difficulty_label() -> None:
    task, vs = _fake_set()
    payload = build_variant_set_export_payload(task, vs)
    assert payload["variants"][0]["difficulty_label"] == "Δ 0"
    assert payload["variants"][1]["difficulty_label"] == "Δ +1"


@pytest.mark.fast
def test_export_payload_can_hide_variant_number() -> None:
    task, vs = _fake_set()
    payload = build_variant_set_export_payload(
        task, vs, include_answers=False, show_variant_number=False
    )
    assert payload["show_variant_number"] is False
