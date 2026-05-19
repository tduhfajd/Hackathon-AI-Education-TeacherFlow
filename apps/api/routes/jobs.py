"""Generation jobs routes — GET /generation_jobs/{id} for polling.

Day 4 PR #18. UI polls this endpoint every 2 sec to watch pipeline progress.
Returns 200 even for failed jobs (status='failed' + error_code/error_detail
in the body) — 5xx is reserved for server crashes, not pipeline failures.

Ownership is checked via the parent variant_set → task chain.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.auth.dependencies import get_current_user
from apps.api.db.models import GenerationJob, User, VariantSet
from apps.api.db.session import get_session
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
