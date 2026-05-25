"""Teacher dashboard stats — variant sets, generations, exports, keep-rate."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.auth.dependencies import get_current_user
from apps.api.db.models import GenerationJob, ModificationEvent, Task, User, VariantSet
from apps.api.db.session import get_session

router = APIRouter(prefix="/stats", tags=["stats"])


class SubjectMetricRow(BaseModel):
    subject_slug: str
    method_family: str
    generations_total: int
    generations_ok: int
    generations_partial: int
    generations_failed: int
    repair_total: int
    judge_disagreements: int
    json_validation_failures: int
    manual_edits: int
    success_rate: float | None


class SubjectMetricsResponse(BaseModel):
    """In-process counters since API worker start (ops/debug)."""

    rows: list[SubjectMetricRow]


class StatsSummaryResponse(BaseModel):
    tasks_count: int
    variant_sets_count: int
    generations_completed: int
    exports_count: int
    avg_keep_rate: float | None
    total_llm_calls: int


@router.get("/subject-metrics", response_model=SubjectMetricsResponse)
async def subject_metrics(
    _user: Annotated[User, Depends(get_current_user)],
) -> SubjectMetricsResponse:
    from apps.api.observability.subject_metrics import get_subject_metrics_snapshot

    rows = [SubjectMetricRow.model_validate(r) for r in get_subject_metrics_snapshot()]
    return SubjectMetricsResponse(rows=rows)


@router.get("/summary", response_model=StatsSummaryResponse)
async def stats_summary(
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> StatsSummaryResponse:
    uid = user.id

    tasks_count = int(
        await session.scalar(
            select(func.count()).select_from(Task).where(Task.user_id == uid)
        )
        or 0
    )
    variant_sets_count = int(
        await session.scalar(
            select(func.count())
            .select_from(VariantSet)
            .join(Task, VariantSet.task_id == Task.id)
            .where(Task.user_id == uid)
        )
        or 0
    )
    generations_completed = int(
        await session.scalar(
            select(func.count())
            .select_from(ModificationEvent)
            .where(
                ModificationEvent.user_id == uid,
                ModificationEvent.event_type == "generation_completed",
            )
        )
        or 0
    )
    exports_count = int(
        await session.scalar(
            select(func.count())
            .select_from(ModificationEvent)
            .where(
                ModificationEvent.user_id == uid,
                ModificationEvent.event_type.in_(
                    ("export_pdf", "export_docx", "export_zip")
                ),
            )
        )
        or 0
    )
    total_llm_calls = int(
        await session.scalar(
            select(func.coalesce(func.sum(GenerationJob.llm_calls_total), 0))
            .select_from(GenerationJob)
            .join(VariantSet, GenerationJob.variant_set_id == VariantSet.id)
            .join(Task, VariantSet.task_id == Task.id)
            .where(Task.user_id == uid, GenerationJob.status == "ok")
        )
        or 0
    )

    events = (
        await session.execute(
            select(ModificationEvent.detail_json)
            .where(
                ModificationEvent.user_id == uid,
                ModificationEvent.event_type == "generation_completed",
            )
            .order_by(ModificationEvent.id.desc())
            .limit(50)
        )
    ).scalars().all()
    rates: list[float] = []
    for detail in events:
        if isinstance(detail, dict) and "keep_rate" in detail:
            try:
                rates.append(float(detail["keep_rate"]))
            except (TypeError, ValueError):
                pass
    avg_keep_rate = round(sum(rates) / len(rates), 3) if rates else None

    return StatsSummaryResponse(
        tasks_count=tasks_count,
        variant_sets_count=variant_sets_count,
        generations_completed=generations_completed,
        exports_count=exports_count,
        avg_keep_rate=avg_keep_rate,
        total_llm_calls=total_llm_calls,
    )
