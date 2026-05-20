"""Tasks routes — POST /tasks, GET /tasks, GET /tasks/{id}.

Day 4 PR #17. A `Task` is the teacher's reference exercise that subsequent
variant_sets are generated from. All endpoints are user-scoped: a teacher
can only see and act on their own tasks. Cross-user access returns 404,
not 403, to avoid leaking existence of other users' resources.

`subject` is constrained to {math, english} for the hackathon demo
(plan §1.1, CLAUDE.md). The DB model leaves the column free-text so future
subjects can be added without a migration; the validation lives at the
API boundary.

`source_type` mirrors the model's CHECK constraint. For Day 4 we only
exercise `text` (paste); `pdf`/`docx`/`img` upload paths land on Day 6+.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.auth.dependencies import get_current_user
from apps.api.db.models import Task, User
from apps.api.db.session import get_session

router = APIRouter(prefix="/tasks", tags=["tasks"])


# --- Schemas ---------------------------------------------------------------

Subject = Literal["math", "english"]
SourceType = Literal["text", "pdf", "docx", "img"]


class CreateTaskRequest(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    subject: Subject
    original_text: str = Field(min_length=1)
    source_type: SourceType = "text"
    tags: list[str] = Field(default_factory=list)


class TaskResponse(BaseModel):
    id: int
    title: str
    subject: str
    source_type: str
    original_text: str
    tags: list[str]
    pinned: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Helpers ---------------------------------------------------------------

async def load_owned_task(session: AsyncSession, task_id: int, user_id: int) -> Task:
    """Fetch a Task by id, asserting ownership. 404 on miss OR cross-user.

    Reused by variants routes (PR #18) so the ownership check stays in one
    place. Same 404 semantics as GET /tasks/{id}: never leak existence.
    """
    task = await session.get(Task, task_id)
    if task is None or task.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="task not found",
        )
    return task


# --- Routes ----------------------------------------------------------------

@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    body: CreateTaskRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TaskResponse:
    task = Task(
        user_id=user.id,
        title=body.title,
        subject=body.subject,
        source_type=body.source_type,
        original_text=body.original_text,
        tags=body.tags,
    )
    session.add(task)
    await session.commit()
    await session.refresh(task)
    return TaskResponse.model_validate(task)


@router.get("", response_model=list[TaskResponse])
async def list_tasks(
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[TaskResponse]:
    result = await session.execute(
        select(Task)
        .where(Task.user_id == user.id)
        .order_by(Task.created_at.desc())
    )
    tasks = result.scalars().all()
    return [TaskResponse.model_validate(t) for t in tasks]


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TaskResponse:
    task = await load_owned_task(session, task_id, user.id)
    return TaskResponse.model_validate(task)


MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


@router.post(
    "/upload",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_task_from_file(
    file: UploadFile,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    title: Annotated[str, Form(min_length=1, max_length=500)] = "",
    subject: Annotated[Subject, Form()] = "math",
) -> TaskResponse:
    from apps.api.pipeline.parser import (
        ParserError,
        UnsupportedMimeTypeError,
        parse,
    )

    content_type = file.content_type or "application/octet-stream"
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="file exceeds 10 MB limit",
        )

    try:
        parsed = parse(data, content_type)
    except UnsupportedMimeTypeError as exc:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=str(exc),
        ) from exc
    except ParserError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    if not parsed.text.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="parsed file contains no text",
        )

    task = Task(
        user_id=user.id,
        title=title,
        subject=subject,
        source_type=parsed.source_type,
        original_text=parsed.text,
    )
    session.add(task)
    await session.commit()
    await session.refresh(task)
    return TaskResponse.model_validate(task)
