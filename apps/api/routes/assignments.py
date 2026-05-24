"""Variant set assignments to classes (plan §8.2, Stage C)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from apps.api.auth.dependencies import get_current_user
from apps.api.classes.assign import (
    MemberParticipation,
    new_assignment_seed,
    plan_random_uniform,
)
from apps.api.db.models import (
    AssignmentRow,
    ClassMember,
    SchoolClass,
    User,
    VariantSet,
    VariantSetAssignment,
)
from apps.api.db.session import get_session
from apps.api.pipeline.variant_readiness import variant_set_ready_for_export
from apps.api.db.events import record_modification_event
from apps.api.exports import render_assignment_pdf
from apps.api.exports.assignment_payload import (
    AssignmentExportMode,
    build_assignment_export_payload,
)
from apps.api.routes.classes import load_owned_class
from apps.api.routes.tasks import load_owned_task

router = APIRouter(prefix="/variant_sets", tags=["assignments"])

ASSIGN_ALGORITHM = "random_uniform"


class AssignmentMemberInput(BaseModel):
    member_id: int
    on_site: bool = True
    remote: bool = False


class CreateAssignmentRequest(BaseModel):
    class_id: int
    members: list[AssignmentMemberInput] | None = None
    seed: str | None = Field(default=None, max_length=64)


class AssignmentWarningsResponse(BaseModel):
    variants_repeat: bool
    unused_variants: bool
    active_count: int
    variant_count: int


class AssignmentRowResponse(BaseModel):
    id: int
    member_id: int
    display_name: str
    variant_id: int
    variant_index: int
    on_site: bool
    remote: bool

    model_config = {"from_attributes": True}


class AssignmentResponse(BaseModel):
    id: int
    variant_set_id: int
    class_id: int
    class_name: str
    algorithm: str
    seed: str
    warnings: AssignmentWarningsResponse
    rows: list[AssignmentRowResponse]


class ShuffleAssignmentRequest(BaseModel):
    seed: str | None = Field(default=None, max_length=64)


async def load_owned_variant_set(
    session: AsyncSession, variant_set_id: int, user_id: int
) -> VariantSet:
    stmt = (
        select(VariantSet)
        .where(VariantSet.id == variant_set_id)
        .options(
            selectinload(VariantSet.variants),
            selectinload(VariantSet.task),
        )
    )
    vs = (await session.execute(stmt)).scalar_one_or_none()
    if vs is None or vs.task.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="variant set not found",
        )
    return vs


async def _load_assignment(
    session: AsyncSession,
    variant_set_id: int,
    assignment_id: int,
    user_id: int,
) -> VariantSetAssignment:
    stmt = (
        select(VariantSetAssignment)
        .where(
            VariantSetAssignment.id == assignment_id,
            VariantSetAssignment.variant_set_id == variant_set_id,
            VariantSetAssignment.user_id == user_id,
        )
        .options(
            selectinload(VariantSetAssignment.rows).selectinload(AssignmentRow.member),
            selectinload(VariantSetAssignment.school_class),
            selectinload(VariantSetAssignment.variant_set),
        )
    )
    row = (await session.execute(stmt)).scalar_one_or_none()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="assignment not found",
        )
    return row


def _resolve_member_inputs(
    body: CreateAssignmentRequest,
    class_members: list[ClassMember],
) -> list[MemberParticipation]:
    by_id = {m.id: m for m in class_members}
    if body.members is None:
        return [
            MemberParticipation(member_id=m.id, on_site=True, remote=False)
            for m in class_members
        ]

    out: list[MemberParticipation] = []
    for item in body.members:
        if item.member_id not in by_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"member {item.member_id} not in class",
            )
        out.append(
            MemberParticipation(
                member_id=item.member_id,
                on_site=item.on_site,
                remote=item.remote,
            )
        )
    return out


async def _create_assignment(
    session: AsyncSession,
    *,
    vs: VariantSet,
    school_class: SchoolClass,
    user_id: int,
    participations: list[MemberParticipation],
    seed: str,
) -> tuple[VariantSetAssignment, AssignmentWarningsResponse]:
    if not variant_set_ready_for_export(vs.status, list(vs.variants)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="variant set not ready for assignment",
        )

    plan = plan_random_uniform(participations, list(vs.variants), seed)
    if not plan.rows:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="no active students (enable on_site or remote)",
        )

    assignment = VariantSetAssignment(
        variant_set_id=vs.id,
        class_id=school_class.id,
        user_id=user_id,
        algorithm=ASSIGN_ALGORITHM,
        seed=seed,
    )
    session.add(assignment)
    await session.flush()

    for planned in plan.rows:
        session.add(
            AssignmentRow(
                assignment_id=assignment.id,
                member_id=planned.member_id,
                variant_id=planned.variant_id,
                variant_index=planned.variant_index,
                on_site=planned.on_site,
                remote=planned.remote,
            )
        )

    await session.commit()
    loaded = await _load_assignment(session, vs.id, assignment.id, user_id)
    loaded_warnings = AssignmentWarningsResponse(
        variants_repeat=plan.variants_repeat,
        unused_variants=plan.unused_variants,
        active_count=len(plan.rows),
        variant_count=len(vs.variants),
    )
    return loaded, loaded_warnings


def _assignment_response(
    assignment: VariantSetAssignment,
    *,
    warnings: AssignmentWarningsResponse | None = None,
) -> AssignmentResponse:
    rows_sorted = sorted(
        assignment.rows,
        key=lambda r: (r.member.sort_order if r.member else 0, r.member_id),
    )
    active_count = len(rows_sorted)
    n_variants = assignment.variant_set.n_variants if assignment.variant_set else 0
    resolved_warnings = warnings or AssignmentWarningsResponse(
        variants_repeat=active_count > n_variants if n_variants else False,
        unused_variants=n_variants > active_count if n_variants else False,
        active_count=active_count,
        variant_count=n_variants,
    )
    return AssignmentResponse(
        id=assignment.id,
        variant_set_id=assignment.variant_set_id,
        class_id=assignment.class_id,
        class_name=assignment.school_class.name,
        algorithm=assignment.algorithm,
        seed=assignment.seed,
        warnings=resolved_warnings,
        rows=[
            AssignmentRowResponse(
                id=row.id,
                member_id=row.member_id,
                display_name=row.member.display_name if row.member else "",
                variant_id=row.variant_id,
                variant_index=row.variant_index,
                on_site=row.on_site,
                remote=row.remote,
            )
            for row in rows_sorted
        ],
    )


@router.post(
    "/{variant_set_id}/assignments",
    response_model=AssignmentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_assignment(
    variant_set_id: int,
    body: CreateAssignmentRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AssignmentResponse:
    vs = await load_owned_variant_set(session, variant_set_id, user.id)
    school_class = await load_owned_class(
        session, body.class_id, user.id, load_members=True
    )
    participations = _resolve_member_inputs(body, school_class.members)
    seed = body.seed or new_assignment_seed()
    assignment, warnings = await _create_assignment(
        session,
        vs=vs,
        school_class=school_class,
        user_id=user.id,
        participations=participations,
        seed=seed,
    )
    return _assignment_response(assignment, warnings=warnings)


@router.get(
    "/{variant_set_id}/assignments/latest",
    response_model=AssignmentResponse | None,
)
async def get_latest_assignment(
    variant_set_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AssignmentResponse | None:
    await load_owned_variant_set(session, variant_set_id, user.id)
    stmt = (
        select(VariantSetAssignment)
        .where(
            VariantSetAssignment.variant_set_id == variant_set_id,
            VariantSetAssignment.user_id == user.id,
        )
        .options(
            selectinload(VariantSetAssignment.rows).selectinload(AssignmentRow.member),
            selectinload(VariantSetAssignment.school_class),
            selectinload(VariantSetAssignment.variant_set),
        )
        .order_by(VariantSetAssignment.created_at.desc(), VariantSetAssignment.id.desc())
        .limit(1)
    )
    assignment = (await session.execute(stmt)).scalar_one_or_none()
    if assignment is None:
        return None
    return _assignment_response(assignment)


@router.post(
    "/{variant_set_id}/assignments/{assignment_id}/shuffle",
    response_model=AssignmentResponse,
)
async def shuffle_assignment(
    variant_set_id: int,
    assignment_id: int,
    body: ShuffleAssignmentRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AssignmentResponse:
    vs = await load_owned_variant_set(session, variant_set_id, user.id)
    previous = await _load_assignment(session, variant_set_id, assignment_id, user.id)
    school_class = await load_owned_class(
        session, previous.class_id, user.id, load_members=True
    )
    participations = [
        MemberParticipation(
            member_id=row.member_id,
            on_site=row.on_site,
            remote=row.remote,
        )
        for row in previous.rows
    ]
    seed = body.seed or new_assignment_seed()
    assignment, warnings = await _create_assignment(
        session,
        vs=vs,
        school_class=school_class,
        user_id=user.id,
        participations=participations,
        seed=seed,
    )
    return _assignment_response(assignment, warnings=warnings)


@router.post("/{variant_set_id}/assignments/{assignment_id}/export")
async def export_assignment_pdf(
    variant_set_id: int,
    assignment_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    mode: Annotated[AssignmentExportMode, Query()],
    show_variant_number: Annotated[bool | None, Query()] = None,
) -> Response:
    vs = await load_owned_variant_set(session, variant_set_id, user.id)
    assignment = await _load_assignment(session, variant_set_id, assignment_id, user.id)
    task = await load_owned_task(session, vs.task_id, user.id)

    if show_variant_number is None:
        show_variant_number = mode == "answer_key"

    try:
        payload = build_assignment_export_payload(
            task,
            vs,
            assignment,
            mode=mode,
            show_variant_number=show_variant_number,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    pdf_bytes = render_assignment_pdf(payload)
    await record_modification_event(
        session,
        user_id=user.id,
        event_type="export_pdf",
        task_id=vs.task_id,
        variant_set_id=variant_set_id,
        detail={
            "assignment_id": assignment_id,
            "assignment_export_mode": mode,
            "show_variant_number": show_variant_number,
        },
    )
    await session.commit()

    suffix = "handouts" if mode == "handouts" else "answer_key"
    filename = f"assignment_{assignment_id}_{suffix}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
