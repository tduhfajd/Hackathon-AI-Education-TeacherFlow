"""In-process subject generation metrics."""

from __future__ import annotations

import pytest

from apps.api.observability.subject_metrics import (
    build_generation_context,
    get_subject_metrics_snapshot,
    record_generation_completed,
    record_generation_failed,
    record_json_validation_failure,
    reset_subject_metrics,
)

pytestmark = pytest.mark.fast


@pytest.fixture(autouse=True)
def _clear_metrics() -> None:
    reset_subject_metrics()
    yield
    reset_subject_metrics()


def test_record_generation_and_failure() -> None:
    ctx = build_generation_context(
        subject_slug="math",
        grade_level=6,
        course_slug=None,
        method_family="math",
        policy_name="math",
        policy_version="1.0",
        request_id="req-1",
    )
    record_generation_completed(
        ctx,
        set_status="ok",
        keep_rate=1.0,
        repair_attempts=0,
        judge_disagreements=0,
    )
    record_generation_failed(ctx, error_code="timeout")
    rows = get_subject_metrics_snapshot()
    assert len(rows) == 1
    assert rows[0]["subject_slug"] == "math"
    assert rows[0]["generations_ok"] == 1
    assert rows[0]["generations_failed"] == 1


def test_json_validation_counter() -> None:
    record_json_validation_failure(prompt="analyzer", request_id="r2")
    rows = get_subject_metrics_snapshot()
    assert rows[0]["json_validation_failures"] == 1
