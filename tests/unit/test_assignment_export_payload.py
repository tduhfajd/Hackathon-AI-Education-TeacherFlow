"""Assignment export payload — fast unit tests (Stage E)."""

from __future__ import annotations

import pytest

from apps.api.db.models import (
    AssignmentRow,
    ClassMember,
    SchoolClass,
    Task,
    Variant,
    VariantSet,
    VariantSetAssignment,
)
from apps.api.exports.assignment_payload import build_assignment_export_payload


def _fixture() -> tuple[Task, VariantSet, VariantSetAssignment]:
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
            id=101,
            variant_set_id=10,
            idx=0,
            content="Q1",
            answer="A1",
        ),
        Variant(
            id=102,
            variant_set_id=10,
            idx=1,
            content="Q2",
            answer="A2",
        ),
    ]
    school_class = SchoolClass(id=5, user_id=1, name="5А")
    assignment = VariantSetAssignment(
        id=7,
        variant_set_id=10,
        class_id=5,
        user_id=1,
        algorithm="random_uniform",
        seed="s1",
    )
    assignment.school_class = school_class
    m1 = ClassMember(id=1, class_id=5, display_name="Аня", sort_order=0)
    m2 = ClassMember(id=2, class_id=5, display_name="Боря", sort_order=1)
    assignment.rows = [
        AssignmentRow(
            id=11,
            assignment_id=7,
            member_id=1,
            variant_id=101,
            variant_index=1,
            on_site=True,
            remote=False,
            member=m1,
        ),
        AssignmentRow(
            id=12,
            assignment_id=7,
            member_id=2,
            variant_id=102,
            variant_index=2,
            on_site=False,
            remote=True,
            member=m2,
        ),
    ]
    return task, vs, assignment


@pytest.mark.fast
def test_handouts_only_on_site_rows() -> None:
    task, vs, assignment = _fixture()
    payload = build_assignment_export_payload(
        task, vs, assignment, mode="handouts", show_variant_number=False
    )
    assert payload["mode"] == "handouts"
    assert payload["show_variant_number"] is False
    assert len(payload["rows"]) == 1
    assert payload["rows"][0]["display_name"] == "Аня"
    assert payload["class_name"] == "5А"


@pytest.mark.fast
def test_answer_key_includes_all_rows() -> None:
    task, vs, assignment = _fixture()
    payload = build_assignment_export_payload(
        task, vs, assignment, mode="answer_key"
    )
    assert len(payload["rows"]) == 2
    assert payload["rows"][1]["answer"] == "A2"


@pytest.mark.fast
def test_handouts_empty_raises() -> None:
    task, vs, assignment = _fixture()
    for row in assignment.rows:
        row.on_site = False
    with pytest.raises(ValueError, match="on_site"):
        build_assignment_export_payload(task, vs, assignment, mode="handouts")
