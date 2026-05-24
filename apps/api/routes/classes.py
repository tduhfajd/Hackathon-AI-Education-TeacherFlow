"""Classes routes — teacher rosters (plan §8.1, Stage B)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from apps.api.auth.dependencies import get_current_user
from apps.api.classes.pseudonyms import (
    generate_pseudonyms,
    parse_display_names,
    parse_names_from_docx,
)
from apps.api.db.models import ClassMember, SchoolClass, User
from apps.api.db.session import get_session

router = APIRouter(prefix="/classes", tags=["classes"])

_DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


# --- Schemas -----------------------------------------------------------------


class ClassSummaryResponse(BaseModel):
    id: int
    name: str
    member_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ClassResponse(BaseModel):
    id: int
    name: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CreateClassRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class PatchClassRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class MemberPayload(BaseModel):
    display_name: str = Field(min_length=1, max_length=120)


class MemberResponse(BaseModel):
    id: int
    display_name: str
    sort_order: int

    model_config = {"from_attributes": True}


class ReplaceMembersRequest(BaseModel):
    members: list[MemberPayload] = Field(default_factory=list)


class GenerateNamesRequest(BaseModel):
    count: int = Field(ge=1, le=60)


class ImportMembersRequest(BaseModel):
    text: str = Field(min_length=1)
    apply: bool = False


class ImportMembersResponse(BaseModel):
    names: list[str]
    count: int
    applied: bool
    members: list[MemberResponse] | None = None


# --- Helpers -----------------------------------------------------------------


async def load_owned_class(
    session: AsyncSession, class_id: int, user_id: int, *, load_members: bool = False
) -> SchoolClass:
    stmt = select(SchoolClass).where(SchoolClass.id == class_id)
    if load_members:
        stmt = stmt.options(selectinload(SchoolClass.members))
    row = (await session.execute(stmt)).scalar_one_or_none()
    if row is None or row.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="class not found",
        )
    return row


def _touch_class(school_class: SchoolClass) -> None:
    school_class.updated_at = datetime.now(UTC)


def _member_responses(members: list[ClassMember]) -> list[MemberResponse]:
    ordered = sorted(members, key=lambda m: (m.sort_order, m.id))
    return [MemberResponse.model_validate(m) for m in ordered]


async def _replace_members(
    session: AsyncSession,
    school_class: SchoolClass,
    payloads: list[MemberPayload],
) -> list[ClassMember]:
    await session.execute(
        delete(ClassMember).where(ClassMember.class_id == school_class.id)
    )
    members: list[ClassMember] = []
    for i, payload in enumerate(payloads):
        member = ClassMember(
            class_id=school_class.id,
            display_name=payload.display_name.strip(),
            sort_order=i,
        )
        session.add(member)
        members.append(member)
    await session.flush()
    return members


async def _append_members(
    session: AsyncSession,
    school_class: SchoolClass,
    display_names: list[str],
) -> list[ClassMember]:
    existing = (
        await session.execute(
            select(ClassMember)
            .where(ClassMember.class_id == school_class.id)
            .order_by(ClassMember.sort_order, ClassMember.id)
        )
    ).scalars().all()
    start_order = len(existing)
    added: list[ClassMember] = []
    for i, name in enumerate(display_names):
        member = ClassMember(
            class_id=school_class.id,
            display_name=name,
            sort_order=start_order + i,
        )
        session.add(member)
        added.append(member)
    await session.flush()
    return added


# --- Routes ------------------------------------------------------------------


@router.get("", response_model=list[ClassSummaryResponse])
async def list_classes(
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[ClassSummaryResponse]:
    rows = (
        await session.execute(
            select(SchoolClass)
            .where(SchoolClass.user_id == user.id)
            .options(selectinload(SchoolClass.members))
            .order_by(SchoolClass.updated_at.desc(), SchoolClass.id.desc())
        )
    ).scalars().all()
    return [
        ClassSummaryResponse(
            id=row.id,
            name=row.name,
            member_count=len(row.members),
            created_at=row.created_at,
            updated_at=row.updated_at,
        )
        for row in rows
    ]


@router.post("", response_model=ClassResponse, status_code=status.HTTP_201_CREATED)
async def create_class(
    body: CreateClassRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ClassResponse:
    school_class = SchoolClass(user_id=user.id, name=body.name.strip())
    session.add(school_class)
    await session.commit()
    await session.refresh(school_class)
    return ClassResponse.model_validate(school_class)


@router.patch("/{class_id}", response_model=ClassResponse)
async def patch_class(
    class_id: int,
    body: PatchClassRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ClassResponse:
    school_class = await load_owned_class(session, class_id, user.id)
    school_class.name = body.name.strip()
    _touch_class(school_class)
    await session.commit()
    await session.refresh(school_class)
    return ClassResponse.model_validate(school_class)


@router.delete("/{class_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_class(
    class_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    school_class = await load_owned_class(session, class_id, user.id)
    await session.delete(school_class)
    await session.commit()


@router.get("/{class_id}/members", response_model=list[MemberResponse])
async def list_members(
    class_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[MemberResponse]:
    school_class = await load_owned_class(session, class_id, user.id, load_members=True)
    return _member_responses(school_class.members)


@router.put("/{class_id}/members", response_model=list[MemberResponse])
async def replace_members(
    class_id: int,
    body: ReplaceMembersRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[MemberResponse]:
    school_class = await load_owned_class(session, class_id, user.id)
    members = await _replace_members(session, school_class, body.members)
    _touch_class(school_class)
    await session.commit()
    return _member_responses(members)


@router.post(
    "/{class_id}/members/generate-names",
    response_model=list[MemberResponse],
    status_code=status.HTTP_201_CREATED,
)
async def generate_member_names(
    class_id: int,
    body: GenerateNamesRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[MemberResponse]:
    school_class = await load_owned_class(session, class_id, user.id)
    names = generate_pseudonyms(body.count)
    await _append_members(session, school_class, names)
    _touch_class(school_class)
    await session.commit()
    school_class = await load_owned_class(session, class_id, user.id, load_members=True)
    return _member_responses(school_class.members)


@router.post("/{class_id}/members/import", response_model=ImportMembersResponse)
async def import_members(
    class_id: int,
    body: ImportMembersRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ImportMembersResponse:
    school_class = await load_owned_class(session, class_id, user.id)
    names = parse_display_names(body.text)
    if not names:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="no valid names in text",
        )
    if not body.apply:
        return ImportMembersResponse(names=names, count=len(names), applied=False)

    await _append_members(session, school_class, names)
    _touch_class(school_class)
    await session.commit()
    school_class = await load_owned_class(session, class_id, user.id, load_members=True)
    return ImportMembersResponse(
        names=names,
        count=len(names),
        applied=True,
        members=_member_responses(school_class.members),
    )


@router.post(
    "/{class_id}/members/import-docx",
    response_model=ImportMembersResponse,
)
async def import_members_docx(
    class_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    file: Annotated[UploadFile, File()],
    apply: bool = Query(default=False),
) -> ImportMembersResponse:
    school_class = await load_owned_class(session, class_id, user.id)
    filename = (file.filename or "").lower()
    content_type = (file.content_type or "").lower()
    if not filename.endswith(".docx") and content_type not in (_DOCX_MIME, "application/octet-stream"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="expected a .docx file",
        )
    raw = await file.read()
    try:
        names = parse_names_from_docx(raw)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    if not names:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="no valid names in docx",
        )
    if not apply:
        return ImportMembersResponse(names=names, count=len(names), applied=False)

    await _append_members(session, school_class, names)
    _touch_class(school_class)
    await session.commit()
    school_class = await load_owned_class(session, class_id, user.id, load_members=True)
    return ImportMembersResponse(
        names=names,
        count=len(names),
        applied=True,
        members=_member_responses(school_class.members),
    )
