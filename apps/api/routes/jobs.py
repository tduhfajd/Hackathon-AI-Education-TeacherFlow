"""Generation jobs routes — GET /generation_jobs/{id} for polling.

Day 4 PR #18. UI polls this endpoint every 2 sec to watch pipeline progress.
Returns 200 even for failed jobs (status='failed' + error_code/error_detail
in the body) — 5xx is reserved for server crashes, not pipeline failures.

Ownership is checked via the parent variant_set → task chain.
"""

from __future__ import annotations

import asyncio
import json
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.auth.dependencies import get_current_user
from apps.api.db.models import GenerationJob, User, VariantSet
from apps.api.db.session import _async_session_factory, get_session
from apps.api.pipeline.progress import step_label
from apps.api.routes.tasks import load_owned_task

router = APIRouter(prefix="/generation_jobs", tags=["jobs"])


class GenerationJobResponse(BaseModel):
    id: int
    variant_set_id: int
    status: str
    step: str | None
    error_code: str | None
    error_detail: str | None
    started_at: datetime | None
    finished_at: datetime | None
    llm_wallclock_ms: int
    llm_calls_total: int = 0
    llm_calls_skipped: int = 0
    llm_tokens_total: int = 0

    model_config = {"from_attributes": True}


@router.get("/{job_id}", response_model=GenerationJobResponse)
async def get_generation_job(
    job_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> GenerationJobResponse:
    job = await session.get(GenerationJob, job_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="generation_job not found",
        )
    vs = await session.get(VariantSet, job.variant_set_id)
    if vs is None:
        # FK cascade should prevent this, but defensive: don't 500 if it ever happens.
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="variant_set not found")
    # Ownership check — raises 404 if cross-user, same semantics as tasks routes.
    await load_owned_task(session, vs.task_id, user.id)
    return GenerationJobResponse.model_validate(job)


@router.get("/{job_id}/stream")
async def stream_generation_job(
    job_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> StreamingResponse:
    """SSE stream of generation job progress (step labels + terminal status)."""
    job = await session.get(GenerationJob, job_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="generation_job not found",
        )
    vs = await session.get(VariantSet, job.variant_set_id)
    if vs is None:
        raise HTTPException(status_code=404, detail="variant_set not found")
    await load_owned_task(session, vs.task_id, user.id)

    async def event_stream():
        last_step: str | None = None
        last_status: str | None = None
        factory = _async_session_factory()
        for _ in range(90):
            async with factory() as poll_session:
                row = await poll_session.get(GenerationJob, job_id)
                if row is None:
                    yield "event: error\ndata: not_found\n\n"
                    return

                if row.step and row.step != last_step:
                    last_step = row.step
                    yield f"event: step\ndata: {json.dumps(row.step, ensure_ascii=False)}\n\n"
                    if row.step == "variants_draft":
                        draft_payload = {"variant_set_id": row.variant_set_id}
                        yield (
                            "event: variants_draft\n"
                            f"data: {json.dumps(draft_payload, ensure_ascii=False)}\n\n"
                        )

                if row.status != last_status:
                    last_status = row.status
                    if row.status in ("ok", "partial", "failed"):
                        payload = {
                            "status": row.status,
                            "variant_set_id": row.variant_set_id,
                            "error_detail": row.error_detail,
                        }
                        yield (
                            "event: done\n"
                            f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
                        )
                        return

            await asyncio.sleep(1.0)

        yield "event: timeout\ndata: timeout\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
