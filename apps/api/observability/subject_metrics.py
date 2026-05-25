"""Subject-level generation observability — structured logs and in-process counters."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from threading import Lock
from typing import Any

logger = logging.getLogger("teacherflow.subject_metrics")

_lock = Lock()


@dataclass(frozen=True)
class SubjectGenerationContext:
    subject_slug: str
    grade_level: int | None
    course_slug: str | None
    method_family: str
    policy_name: str
    policy_version: str
    request_id: str | None = None
    prompt_versions: dict[str, str] | None = None


def _bucket_key(ctx: SubjectGenerationContext) -> tuple[str, str]:
    return (ctx.subject_slug, ctx.method_family)


@dataclass
class _Bucket:
    generations_ok: int = 0
    generations_failed: int = 0
    generations_partial: int = 0
    repair_total: int = 0
    judge_disagreements: int = 0
    json_validation_failures: int = 0
    manual_edits: int = 0


@dataclass
class SubjectMetricsStore:
    buckets: dict[tuple[str, str], _Bucket] = field(default_factory=dict)

    def snapshot(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for (subject, family), b in sorted(self.buckets.items()):
            total = b.generations_ok + b.generations_failed + b.generations_partial
            rows.append(
                {
                    "subject_slug": subject,
                    "method_family": family,
                    "generations_total": total,
                    "generations_ok": b.generations_ok,
                    "generations_partial": b.generations_partial,
                    "generations_failed": b.generations_failed,
                    "repair_total": b.repair_total,
                    "judge_disagreements": b.judge_disagreements,
                    "json_validation_failures": b.json_validation_failures,
                    "manual_edits": b.manual_edits,
                    "success_rate": round(
                        (b.generations_ok + b.generations_partial) / total, 3
                    )
                    if total
                    else None,
                }
            )
        return rows


_store = SubjectMetricsStore()


def reset_subject_metrics() -> None:
    """Clear in-process counters (tests only)."""
    with _lock:
        _store.buckets.clear()


def get_subject_metrics_snapshot() -> list[dict[str, Any]]:
    with _lock:
        return _store.snapshot()


def _log_event(event: str, ctx: SubjectGenerationContext, **extra: Any) -> None:
    payload = {
        "event": event,
        "subject_slug": ctx.subject_slug,
        "grade_level": ctx.grade_level,
        "course_slug": ctx.course_slug,
        "method_family": ctx.method_family,
        "policy_name": ctx.policy_name,
        "policy_version": ctx.policy_version,
        "request_id": ctx.request_id,
    }
    if ctx.prompt_versions:
        payload["prompt_versions"] = ctx.prompt_versions
    payload.update(extra)
    logger.info("%s %s", event, payload)


def record_generation_completed(
    ctx: SubjectGenerationContext,
    *,
    set_status: str,
    keep_rate: float,
    repair_attempts: int,
    judge_disagreements: int,
) -> None:
    key = _bucket_key(ctx)
    with _lock:
        bucket = _store.buckets.setdefault(key, _Bucket())
        if set_status == "ok":
            bucket.generations_ok += 1
        else:
            bucket.generations_partial += 1
        bucket.repair_total += repair_attempts
        bucket.judge_disagreements += judge_disagreements
    _log_event(
        "generation.completed",
        ctx,
        set_status=set_status,
        keep_rate=keep_rate,
        repair_attempts=repair_attempts,
        judge_disagreements=judge_disagreements,
    )


def record_generation_failed(
    ctx: SubjectGenerationContext,
    *,
    error_code: str,
) -> None:
    key = _bucket_key(ctx)
    with _lock:
        _store.buckets.setdefault(key, _Bucket()).generations_failed += 1
    _log_event("generation.failed", ctx, error_code=error_code)


def record_json_validation_failure(*, prompt: str, request_id: str | None) -> None:
    with _lock:
        bucket = _store.buckets.setdefault(("*", "*"), _Bucket())
        bucket.json_validation_failures += 1
    logger.warning(
        "llm.json_validation_failure",
        extra={"prompt": prompt, "request_id": request_id},
    )


def build_generation_context(
    *,
    subject_slug: str,
    grade_level: int | None,
    course_slug: str | None,
    method_family: str | None,
    policy_name: str,
    policy_version: str,
    request_id: str | None = None,
) -> SubjectGenerationContext:
    from apps.api.subjects.loader import get_subject

    family = method_family
    if not family:
        entry = get_subject(subject_slug)
        family = entry.method_family if entry else "generic"
    return SubjectGenerationContext(
        subject_slug=subject_slug,
        grade_level=grade_level,
        course_slug=course_slug,
        method_family=family,
        policy_name=policy_name,
        policy_version=policy_version,
        request_id=request_id,
    )


def record_manual_edit(
    ctx: SubjectGenerationContext,
    *,
    event_type: str,
) -> None:
    key = _bucket_key(ctx)
    with _lock:
        _store.buckets.setdefault(key, _Bucket()).manual_edits += 1
    _log_event("teacher.manual_edit", ctx, modification_event=event_type)
