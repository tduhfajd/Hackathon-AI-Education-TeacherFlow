"""Tasks routes — POST /tasks, GET /tasks, GET /tasks/{id}, PATCH, DELETE.

Day 4 PR #17. A `Task` is the teacher's reference exercise that subsequent
variant_sets are generated from. All endpoints are user-scoped: a teacher
can only see and act on their own tasks. Cross-user access returns 404,
not 403, to avoid leaking existence of other users' resources.

`subject` is validated against `apps/api/subjects/catalog.yaml` (2026 RF
school subjects). Legacy tasks may omit `grade_level`; new tasks with a
grade must match catalog rules for subject/course availability.

`source_type` mirrors the model's CHECK constraint. For Day 4 we only
exercise `text` (paste); `pdf`/`docx`/`img` upload paths land on Day 6+.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile, status
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.auth.dependencies import get_current_user
from apps.api.db.events import record_modification_event
from apps.api.db.models import ModificationEvent, Task, User
from apps.api.db.session import get_session
from apps.api.exports.html_sanitize import html_to_plain_text, sanitize_html
from apps.api.llm.base import LLMError
from apps.api.pipeline.analyzer import analyze_reference
from apps.api.ratelimit import enforce_generate_limit
from apps.api.subjects.validation import resolve_task_subject_fields

router = APIRouter(prefix="/tasks", tags=["tasks"])


# --- Schemas ---------------------------------------------------------------

SourceType = Literal["text", "pdf", "docx", "pptx", "img"]


class CreateTaskRequest(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    subject: str = Field(min_length=1, max_length=50)
    grade_level: int | None = Field(default=None, ge=1, le=11)
    course_slug: str | None = Field(default=None, max_length=50)
    original_text: str = Field(min_length=1)
    original_text_html: str | None = Field(default=None, min_length=1)
    source_type: SourceType = "text"
    tags: list[str] = Field(default_factory=list)

    @field_validator("course_slug", mode="before")
    @classmethod
    def empty_course_to_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value


class PatchTaskRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=500)
    original_text: str | None = Field(default=None, min_length=1)
    original_text_html: str | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def require_at_least_one_field(self) -> PatchTaskRequest:
        if (
            self.title is None
            and self.original_text is None
            and self.original_text_html is None
        ):
            raise ValueError(
                "at least one of title, original_text, or original_text_html is required"
            )
        return self


class TaskResponse(BaseModel):
    id: int
    title: str
    subject: str
    grade_level: int | None = None
    course_slug: str | None = None
    subject_catalog_version: str | None = None
    source_type: str
    original_text: str
    original_text_html: str | None = None
    tags: list[str]
    pinned: bool
    created_at: datetime
    analyzed_profile: dict | None = None
    methodical_advice: dict | None = None

    model_config = {"from_attributes": True}

    @classmethod
    def from_task(cls, task: Task) -> TaskResponse:
        data = TaskResponse.model_validate(task)
        return data.model_copy(
            update={
                "analyzed_profile": task.analyzed_json,
                "methodical_advice": task.methodical_advice_json,
            }
        )


class AnalyzeTaskRequest(BaseModel):
    """Optional fixture override for deterministic tests (LLM_BACKEND=fake)."""

    fixture_id: str | None = Field(default=None, max_length=100)


class AnalyzeTaskResponse(BaseModel):
    analyzed_profile: dict
    cache_hit: bool


class ReferenceMethodicalCheckRequest(BaseModel):
    """Request for the advisory methodical check of the reference (эталон).

    ``auto=True`` selects general + subject/grade-matching materials; otherwise
    ``material_ids`` must list the materials explicitly. ``fixture_id`` is a
    deterministic override for fake/recorded backends (defaults to
    ``task-{id}``).
    """

    auto: bool = True
    material_ids: list[int] | None = Field(default=None, max_length=5)
    fixture_id: str | None = Field(default=None, max_length=100)

    @model_validator(mode="after")
    def require_selection(self) -> ReferenceMethodicalCheckRequest:
        if not self.auto and not self.material_ids:
            raise ValueError("material_ids required when auto=false")
        return self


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
    original_text = body.original_text
    original_text_html: str | None = None
    if body.original_text_html:
        clean = sanitize_html(body.original_text_html)
        original_text_html = clean
        original_text = html_to_plain_text(clean)

    subject, catalog_version, grade_level, course_slug = resolve_task_subject_fields(
        body.subject,
        body.grade_level,
        body.course_slug,
    )
    task = Task(
        user_id=user.id,
        title=body.title,
        subject=subject,
        grade_level=grade_level,
        course_slug=course_slug,
        subject_catalog_version=catalog_version,
        source_type=body.source_type,
        original_text=original_text,
        original_text_html=original_text_html,
        tags=body.tags,
    )
    session.add(task)
    await session.commit()
    await session.refresh(task)
    return TaskResponse.from_task(task)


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
    return [TaskResponse.from_task(t) for t in tasks]


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TaskResponse:
    task = await load_owned_task(session, task_id, user.id)
    return TaskResponse.from_task(task)


@router.post("/{task_id}/analyze", response_model=AnalyzeTaskResponse)
async def analyze_task(
    task_id: int,
    body: AnalyzeTaskRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AnalyzeTaskResponse:
    """Run the analyzer on the reference task and cache profile on the task row."""
    enforce_generate_limit(user.id)
    task = await load_owned_task(session, task_id, user.id)
    fixture_id = body.fixture_id or f"user-{task.id}"
    try:
        profile, cache_hit = analyze_reference(
            task_text=task.original_text,
            fixture_id=fixture_id,
            cached_profile=task.analyzed_json,
            task_subject=task.subject,
            grade_level=task.grade_level,
            course_slug=task.course_slug,
        )
    except LLMError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    if not cache_hit:
        task.analyzed_json = profile.model_dump()
        await session.commit()
        await session.refresh(task)

    return AnalyzeTaskResponse(
        analyzed_profile=profile.model_dump(),
        cache_hit=cache_hit,
    )


@router.post("/{task_id}/methodical-check", response_model=dict)
async def methodical_check_reference(
    task_id: int,
    body: ReferenceMethodicalCheckRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    """Advisory methodical compliance of the REFERENCE task (эталон).

    Reference-first prep tool: checks the эталон against the teacher's materials
    *before* generation and writes ``tasks.methodical_advice_json``. Decoupled
    and fail-open — advisor errors yield ``status=error`` with empty notes and
    never block. Independent from the variant-set check; touches nothing in the
    generation path.
    """
    from datetime import timezone

    from apps.api.pipeline.methodical_advisor import (
        MaterialContext,
        methodical_reference_advice,
    )
    from apps.api.pipeline.schemas import MethodicalAdvice
    from apps.api.routes.methodical import resolve_check_materials

    task = await load_owned_task(session, task_id, user.id)

    materials = await resolve_check_materials(
        session,
        user.id,
        auto=body.auto,
        material_ids=body.material_ids,
        subject=task.subject,
        grade_level=task.grade_level,
    )

    now_iso = datetime.now(tz=timezone.utc).isoformat()
    material_ids = [m.id for m in materials]

    # No materials → nothing to compare against; aligned by definition.
    if not materials:
        advice = MethodicalAdvice(
            status="ok", notes=[], material_ids=[], checked_at=now_iso
        )
        task.methodical_advice_json = advice.model_dump()
        await session.commit()
        return advice.model_dump()

    material_ctx = [
        MaterialContext(
            title=m.title, material_type=m.material_type, text=m.extracted_text
        )
        for m in materials
    ]
    fixture_id = body.fixture_id or f"task-{task.id}"

    try:
        advice = methodical_reference_advice(
            reference_text=task.original_text,
            materials=material_ctx,
            fixture_id=fixture_id,
        )
    except LLMError as exc:
        advice = MethodicalAdvice(
            status="error",
            notes=[],
            material_ids=material_ids,
            checked_at=now_iso,
            error=str(exc),
        )
        task.methodical_advice_json = advice.model_dump()
        await session.commit()
        return advice.model_dump()

    # Reference check has no variants — drop any stray indexes the LLM emitted.
    for note in advice.notes:
        note.variant_indexes = []
    advice.material_ids = material_ids
    advice.checked_at = now_iso

    task.methodical_advice_json = advice.model_dump()
    await session.commit()
    return advice.model_dump()


@router.patch("/{task_id}", response_model=TaskResponse)
async def patch_task(
    task_id: int,
    body: PatchTaskRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TaskResponse:
    task = await load_owned_task(session, task_id, user.id)
    if body.title is not None:
        task.title = body.title
    before_snapshot: dict[str, str | None] | None = None
    text_changed = False
    if body.original_text_html is not None:
        before_snapshot = {
            "original_text": task.original_text,
            "original_text_html": task.original_text_html,
        }
        clean = sanitize_html(body.original_text_html)
        task.original_text_html = clean
        task.original_text = html_to_plain_text(clean)
        text_changed = True
    elif body.original_text is not None:
        before_snapshot = {
            "original_text": task.original_text,
            "original_text_html": task.original_text_html,
        }
        task.original_text = body.original_text
        task.original_text_html = None
        text_changed = True
    if text_changed:
        task.analyzed_json = None
        from apps.api.observability.subject_metrics import (
            build_generation_context,
            record_manual_edit,
        )
        from apps.api.policies import resolve_policy_for_subject

        policy = resolve_policy_for_subject(
            task.subject, course_slug=task.course_slug
        )
        record_manual_edit(
            build_generation_context(
                subject_slug=task.subject,
                grade_level=task.grade_level,
                course_slug=task.course_slug,
                method_family=None,
                policy_name=policy.policy_name,
                policy_version=policy.policy_version,
            ),
            event_type="task_reference_edit",
        )
        if before_snapshot is not None and (
            before_snapshot["original_text"] != task.original_text
            or before_snapshot.get("original_text_html") != task.original_text_html
        ):
            await record_modification_event(
                session,
                user_id=user.id,
                event_type="task_edited",
                task_id=task.id,
                detail={"before": before_snapshot},
            )
    await session.commit()
    await session.refresh(task)
    return TaskResponse.from_task(task)


class RollbackTaskRequest(BaseModel):
    event_id: int


@router.post("/{task_id}/rollback", response_model=TaskResponse)
async def rollback_task(
    task_id: int,
    body: RollbackTaskRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TaskResponse:
    """Restore reference text from a prior ``task_edited`` event snapshot."""
    task = await load_owned_task(session, task_id, user.id)

    event = await session.get(ModificationEvent, body.event_id)
    if (
        event is None
        or event.user_id != user.id
        or event.task_id != task_id
        or event.event_type != "task_edited"
    ):
        raise HTTPException(status_code=404, detail="rollback event not found")

    detail = event.detail_json or {}
    before = detail.get("before")
    if not isinstance(before, dict):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="event has no restorable snapshot",
        )

    task.original_text = str(before.get("original_text", task.original_text))
    html_val = before.get("original_text_html")
    task.original_text_html = str(html_val) if html_val is not None else None
    task.analyzed_json = None

    await record_modification_event(
        session,
        user_id=user.id,
        event_type="task_edited",
        task_id=task.id,
        detail={"rollback_from_event_id": body.event_id},
    )
    await session.commit()
    await session.refresh(task)
    return TaskResponse.from_task(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    task = await load_owned_task(session, task_id, user.id)
    await session.delete(task)
    await session.commit()


class ModificationEventResponse(BaseModel):
    id: int
    event_type: str
    task_id: int | None
    variant_set_id: int | None
    variant_id: int | None
    detail: dict
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get(
    "/{task_id}/modification_events",
    response_model=list[ModificationEventResponse],
)
async def list_modification_events(
    task_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    limit: int = 50,
) -> list[ModificationEventResponse]:
    await load_owned_task(session, task_id, user.id)
    cap = min(max(limit, 1), 200)
    rows = (
        await session.execute(
            select(ModificationEvent)
            .where(ModificationEvent.task_id == task_id)
            .order_by(ModificationEvent.created_at.desc())
            .limit(cap)
        )
    ).scalars().all()
    return [
        ModificationEventResponse(
            id=r.id,
            event_type=r.event_type,
            task_id=r.task_id,
            variant_set_id=r.variant_set_id,
            variant_id=r.variant_id,
            detail=r.detail_json or {},
            created_at=r.created_at,
        )
        for r in rows
    ]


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
    subject: Annotated[str, Form(min_length=1, max_length=50)] = "math",
    grade_level: Annotated[int | None, Form()] = None,
    course_slug: Annotated[str | None, Form(max_length=50)] = None,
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

    canonical_subject, catalog_version, grade, course = resolve_task_subject_fields(
        subject,
        grade_level,
        course_slug,
    )
    task = Task(
        user_id=user.id,
        title=title,
        subject=canonical_subject,
        grade_level=grade,
        course_slug=course,
        subject_catalog_version=catalog_version,
        source_type=parsed.source_type,
        original_text=parsed.text,
    )
    session.add(task)
    await session.commit()
    await session.refresh(task)
    return TaskResponse.from_task(task)
