"""Methodical materials routes — teacher-uploaded reference documents.

CRUD for the advisory "Методические материалы" section (spec:
`.planning/2026-05-29-methodical-materials.md`). Materials are per-user
reference docs (методичка, КТП, критерии, ...) parsed to text on upload and
later fed to the decoupled methodical-compliance advisor. This module owns
upload/list/get/patch/delete/download; the compliance check itself lives in
`routes/variants.py` (it reads, never writes, these rows).

All endpoints are user-scoped: cross-user access returns 404 (never leak
existence), mirroring `tasks.load_owned_task`.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.auth.dependencies import get_current_user
from apps.api.db.models import (
    MATERIAL_SCOPES,
    MATERIAL_TYPES,
    MethodicalMaterial,
    User,
)
from apps.api.db.session import get_session
from apps.api.media_store import (
    _ALLOWED_DOC_MIME,
    find_document_path,
    save_document,
)

router = APIRouter(prefix="/methodical", tags=["methodical"])

# Small reference docs only — large docs are deferred to a future RAG pass.
MAX_MATERIAL_BYTES = 2 * 1024 * 1024  # 2 MB
MAX_MATERIAL_CHARS = 6000

# Cap on materials fed to a single advisory check (reference or variant set).
# Keeps the advisor prompt bounded and latency predictable.
MAX_MATERIALS_PER_CHECK = 5

# parser source_type → MethodicalMaterial.source_type (docx|txt)
_MIME_TO_SOURCE_TYPE = {
    "text/plain": "txt",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
}


# --- Schemas ---------------------------------------------------------------


class MaterialResponse(BaseModel):
    id: int
    title: str
    material_type: str
    scope: str
    subject: str | None = None
    grade_level: int | None = None
    course_slug: str | None = None
    topic_tag: str | None = None
    source_type: str
    char_count: int
    has_blob: bool
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_model(cls, m: MethodicalMaterial) -> MaterialResponse:
        return cls(
            id=m.id,
            title=m.title,
            material_type=m.material_type,
            scope=m.scope,
            subject=m.subject,
            grade_level=m.grade_level,
            course_slug=m.course_slug,
            topic_tag=m.topic_tag,
            source_type=m.source_type,
            char_count=m.char_count,
            has_blob=bool(m.blob_ref),
            created_at=m.created_at,
            updated_at=m.updated_at,
        )


class MaterialDetailResponse(MaterialResponse):
    extracted_text: str


class MaterialUploadResponse(MaterialResponse):
    truncated: bool


class UpdateMaterialRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=500)
    material_type: str | None = Field(default=None, max_length=30)
    scope: str | None = Field(default=None, max_length=20)
    subject: str | None = Field(default=None, max_length=50)
    grade_level: int | None = Field(default=None, ge=1, le=11)
    course_slug: str | None = Field(default=None, max_length=50)
    topic_tag: str | None = Field(default=None, max_length=200)
    extracted_text: str | None = Field(default=None, min_length=1)


# --- Helpers ---------------------------------------------------------------


async def load_owned_material(
    session: AsyncSession, material_id: int, user_id: int
) -> MethodicalMaterial:
    """Fetch a material by id, asserting ownership. 404 on miss OR cross-user."""
    material = await session.get(MethodicalMaterial, material_id)
    if material is None or material.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="material not found",
        )
    return material


def _validate_classification(
    *,
    material_type: str,
    scope: str,
    subject: str | None,
    grade_level: int | None,
    course_slug: str | None,
) -> tuple[str | None, int | None, str | None]:
    """Enforce enums + scope/subject invariant. Returns normalized (subject,
    grade_level, course_slug): general scope nulls them out; subject scope
    requires subject. Raises 422 on violation.
    """
    if material_type not in MATERIAL_TYPES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"material_type must be one of {MATERIAL_TYPES}",
        )
    if scope not in MATERIAL_SCOPES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"scope must be one of {MATERIAL_SCOPES}",
        )
    if scope == "general":
        return None, None, None
    # scope == "subject"
    subj = (subject or "").strip().lower()
    if not subj:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="subject is required when scope=subject",
        )
    course = course_slug.strip() if course_slug and course_slug.strip() else None
    return subj, grade_level, course


async def resolve_check_materials(
    session: AsyncSession,
    user_id: int,
    *,
    auto: bool,
    material_ids: list[int] | None,
    subject: str | None,
    grade_level: int | None,
) -> list[MethodicalMaterial]:
    """Resolve the materials for an advisory check, ownership-enforced.

    Shared by the reference check (``POST /tasks/{id}/methodical-check``) and the
    variant-set check. ``auto`` picks general-scope materials plus subject-scoped
    ones matching the task's subject/grade (grade-agnostic materials always
    match); otherwise the explicit ``material_ids`` are loaded. Both paths cap at
    ``MAX_MATERIALS_PER_CHECK`` and 404 on a cross-user / missing id.
    """
    if auto:
        rows = list(
            (
                await session.execute(
                    select(MethodicalMaterial).where(
                        MethodicalMaterial.user_id == user_id
                    )
                )
            )
            .scalars()
            .all()
        )
        return [
            m
            for m in rows
            if m.scope == "general"
            or (
                m.subject == subject
                and (m.grade_level is None or m.grade_level == grade_level)
            )
        ][:MAX_MATERIALS_PER_CHECK]

    ids = material_ids or []
    if len(ids) > MAX_MATERIALS_PER_CHECK:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"at most {MAX_MATERIALS_PER_CHECK} materials per check",
        )
    materials: list[MethodicalMaterial] = []
    for mid in ids:
        materials.append(await load_owned_material(session, mid, user_id))
    return materials


# --- Routes ----------------------------------------------------------------


@router.get("", response_model=list[MaterialResponse])
async def list_materials(
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    q: Annotated[str | None, Query(max_length=200)] = None,
    subject: Annotated[str | None, Query(max_length=50)] = None,
    grade: Annotated[int | None, Query(ge=1, le=11)] = None,
    material_type: Annotated[str | None, Query(max_length=30)] = None,
    scope: Annotated[str | None, Query(max_length=20)] = None,
) -> list[MaterialResponse]:
    stmt = (
        select(MethodicalMaterial)
        .where(MethodicalMaterial.user_id == user.id)
        .order_by(MethodicalMaterial.created_at.desc())
    )
    rows = list((await session.execute(stmt)).scalars().all())
    if subject and subject.strip():
        subj = subject.strip().lower()
        rows = [m for m in rows if m.subject == subj]
    if grade is not None:
        rows = [m for m in rows if m.grade_level == grade]
    if material_type and material_type.strip():
        mt = material_type.strip()
        rows = [m for m in rows if m.material_type == mt]
    if scope and scope.strip():
        sc = scope.strip()
        rows = [m for m in rows if m.scope == sc]
    if q and q.strip():
        needle = q.strip().casefold()
        rows = [
            m
            for m in rows
            if needle in m.title.casefold()
            or (m.topic_tag and needle in m.topic_tag.casefold())
        ]
    return [MaterialResponse.from_model(m) for m in rows]


@router.post(
    "/upload",
    response_model=MaterialUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_material(
    file: UploadFile,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    title: Annotated[str, Form(min_length=1, max_length=500)],
    material_type: Annotated[str, Form(max_length=30)],
    scope: Annotated[str, Form(max_length=20)] = "general",
    subject: Annotated[str | None, Form(max_length=50)] = None,
    grade_level: Annotated[int | None, Form()] = None,
    course_slug: Annotated[str | None, Form(max_length=50)] = None,
    topic_tag: Annotated[str | None, Form(max_length=200)] = None,
) -> MaterialUploadResponse:
    from apps.api.pipeline.parser import ParserError, parse

    content_type = (file.content_type or "").lower()
    if content_type not in _ALLOWED_DOC_MIME:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Поддерживаются только DOCX и TXT",
        )

    norm_subject, norm_grade, norm_course = _validate_classification(
        material_type=material_type,
        scope=scope,
        subject=subject,
        grade_level=grade_level,
        course_slug=course_slug,
    )

    data = await file.read()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Пустой файл",
        )
    if len(data) > MAX_MATERIAL_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Файл больше 2 МБ",
        )

    try:
        parsed = parse(data, content_type)
    except ParserError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    text = parsed.text.strip()
    if not text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Документ не содержит текста",
        )

    truncated = len(text) > MAX_MATERIAL_CHARS
    if truncated:
        text = text[:MAX_MATERIAL_CHARS]

    # Persist the original blob (download + future RAG). Best-effort: a storage
    # failure must not lose the parsed text, so we keep blob_ref=None on error.
    blob_ref: str | None = None
    try:
        blob_ref, _path = save_document(data=data, content_type=content_type)
    except ValueError:
        blob_ref = None

    material = MethodicalMaterial(
        user_id=user.id,
        title=title,
        material_type=material_type,
        scope=scope,
        subject=norm_subject,
        grade_level=norm_grade,
        course_slug=norm_course,
        topic_tag=topic_tag.strip() if topic_tag and topic_tag.strip() else None,
        source_type=_MIME_TO_SOURCE_TYPE[content_type],
        blob_ref=blob_ref,
        extracted_text=text,
        char_count=len(text),
    )
    session.add(material)
    await session.commit()
    await session.refresh(material)

    resp = MaterialResponse.from_model(material)
    return MaterialUploadResponse(**resp.model_dump(), truncated=truncated)


@router.get("/{material_id}", response_model=MaterialDetailResponse)
async def get_material(
    material_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> MaterialDetailResponse:
    material = await load_owned_material(session, material_id, user.id)
    resp = MaterialResponse.from_model(material)
    return MaterialDetailResponse(
        **resp.model_dump(), extracted_text=material.extracted_text
    )


@router.patch("/{material_id}", response_model=MaterialResponse)
async def patch_material(
    material_id: int,
    body: UpdateMaterialRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> MaterialResponse:
    material = await load_owned_material(session, material_id, user.id)

    new_type = body.material_type if body.material_type is not None else material.material_type
    new_scope = body.scope if body.scope is not None else material.scope
    # When scope flips to subject, subject must come from body or already exist.
    new_subject = body.subject if body.subject is not None else material.subject
    new_grade = body.grade_level if body.grade_level is not None else material.grade_level
    new_course = body.course_slug if body.course_slug is not None else material.course_slug

    norm_subject, norm_grade, norm_course = _validate_classification(
        material_type=new_type,
        scope=new_scope,
        subject=new_subject,
        grade_level=new_grade,
        course_slug=new_course,
    )

    if body.title is not None:
        material.title = body.title
    material.material_type = new_type
    material.scope = new_scope
    material.subject = norm_subject
    material.grade_level = norm_grade
    material.course_slug = norm_course
    if body.topic_tag is not None:
        material.topic_tag = body.topic_tag.strip() or None
    if body.extracted_text is not None:
        text = body.extracted_text.strip()
        if not text:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="extracted_text не может быть пустым",
            )
        if len(text) > MAX_MATERIAL_CHARS:
            text = text[:MAX_MATERIAL_CHARS]
        material.extracted_text = text
        material.char_count = len(text)
    material.updated_at = datetime.now(tz=timezone.utc)

    await session.commit()
    await session.refresh(material)
    return MaterialResponse.from_model(material)


@router.delete("/{material_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_material(
    material_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    material = await load_owned_material(session, material_id, user.id)
    blob_ref = material.blob_ref
    await session.delete(material)
    await session.commit()
    # Best-effort blob cleanup after the row is gone — a missing file is fine.
    if blob_ref:
        path = find_document_path(blob_ref)
        if path is not None:
            try:
                path.unlink()
            except OSError:
                pass


@router.get("/{material_id}/download")
async def download_material(
    material_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> FileResponse:
    material = await load_owned_material(session, material_id, user.id)
    if not material.blob_ref:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="original file not stored",
        )
    path = find_document_path(material.blob_ref)
    if path is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="original file not found",
        )
    suffix = path.suffix.lower()
    media_type = next(
        (mime for mime, ext in _ALLOWED_DOC_MIME.items() if ext == suffix),
        "application/octet-stream",
    )
    return FileResponse(path, media_type=media_type, filename=f"{material.title}{suffix}")
