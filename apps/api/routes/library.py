"""Library routes — search tasks by title, pin favorites.

Day 9. Library fields live on ``tasks`` (``tags``, ``pinned``) per plan §1.3;
this module exposes the teacher-facing ``/library`` API without tag filters.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.auth.dependencies import get_current_user
from apps.api.db.models import Task, User
from apps.api.db.session import get_session
from apps.api.routes.tasks import TaskResponse, load_owned_task

router = APIRouter(prefix="/library", tags=["library"])


class PinTaskRequest(BaseModel):
    pinned: bool


@router.get("", response_model=list[TaskResponse])
async def list_library(
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    q: Annotated[str | None, Query(max_length=200)] = None,
    subject: Annotated[str | None, Query(max_length=50)] = None,
    tag: Annotated[str | None, Query(max_length=100)] = None,
) -> list[TaskResponse]:
    stmt = (
        select(Task)
        .where(Task.user_id == user.id)
        .order_by(Task.pinned.desc(), Task.created_at.desc())
    )
    result = await session.execute(stmt)
    tasks = list(result.scalars().all())
    if subject and subject.strip():
        subj = subject.strip().lower()
        tasks = [t for t in tasks if t.subject == subj]
    if tag and tag.strip():
        needle = tag.strip().casefold()
        tasks = [
            t
            for t in tasks
            if any(needle in tg.casefold() for tg in (t.tags or []))
        ]
    if q and q.strip():
        needle = q.strip().casefold()
        tasks = [t for t in tasks if needle in t.title.casefold()]
    return [TaskResponse.from_task(t) for t in tasks]


@router.patch("/{task_id}/pin", response_model=TaskResponse)
async def set_task_pinned(
    task_id: int,
    body: PinTaskRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TaskResponse:
    task = await load_owned_task(session, task_id, user.id)
    task.pinned = body.pinned
    await session.commit()
    await session.refresh(task)
    return TaskResponse.from_task(task)
