"""Export routes — PDF, DOCX, and ZIP handouts for completed variant sets."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from apps.api.auth.dependencies import get_current_user
from apps.api.db.events import record_modification_event
from apps.api.db.models import User, VariantSet
from apps.api.db.session import get_session
from apps.api.exports import (
    render_variant_set_docx,
    render_variant_set_pdf,
    render_variant_set_zip,
)
from apps.api.exports.payload import ExportLayout, build_variant_set_export_payload
from apps.api.pipeline.variant_readiness import variant_set_ready_for_export
from apps.api.routes.tasks import load_owned_task

router = APIRouter(prefix="/exports", tags=["exports"])

_DOCX_MEDIA = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
)


async def _load_exportable_variant_set(
    session: AsyncSession,
    variant_set_id: int,
    user_id: int,
    *,
    layout: ExportLayout = "handout",
    include_answers: bool = True,
    variant_idx: int | None = None,
    answers_only: bool = False,
    show_variant_number: bool = True,
) -> tuple[VariantSet, dict]:
    vs = (await session.execute(
        select(VariantSet)
        .where(VariantSet.id == variant_set_id)
        .options(selectinload(VariantSet.variants))
    )).scalar_one_or_none()

    if vs is None:
        raise HTTPException(status_code=404, detail="variant_set not found")

    task = await load_owned_task(session, vs.task_id, user_id)

    if not variant_set_ready_for_export(vs.status, list(vs.variants)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="variant_set is not ready for export",
        )

    if variant_idx is not None:
        idx_values = {v.idx for v in vs.variants}
        if variant_idx not in idx_values:
            raise HTTPException(status_code=404, detail="variant not found")

    try:
        payload = build_variant_set_export_payload(
            task,
            vs,
            layout=layout,
            include_answers=include_answers,
            variant_idx=variant_idx,
            answers_only=answers_only,
            show_variant_number=show_variant_number,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return vs, payload


def _pdf_filename(
    variant_set_id: int,
    *,
    layout: ExportLayout,
    include_answers: bool,
    variant_idx: int | None,
    answers_only: bool,
) -> str:
    if answers_only:
        return f"variants_{variant_set_id}_answers_only.pdf"
    if variant_idx is not None:
        return f"variants_{variant_set_id}_v{variant_idx + 1}.pdf"
    suffix = "handout" if layout == "handout" else "all"
    if not include_answers:
        suffix += "_no_answers"
    return f"variants_{variant_set_id}_{suffix}.pdf"


@router.get("/{variant_set_id}/pdf")
async def export_variant_set_pdf(
    variant_set_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    layout: Annotated[ExportLayout, Query()] = "handout",
    include_answers: Annotated[bool, Query()] = True,
    variant_idx: Annotated[int | None, Query(ge=0, le=9)] = None,
    answers_only: Annotated[bool, Query()] = False,
    show_variant_number: Annotated[bool, Query()] = True,
) -> Response:
    if answers_only and variant_idx is not None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="answers_only and variant_idx are mutually exclusive",
        )

    vs, payload = await _load_exportable_variant_set(
        session,
        variant_set_id,
        user.id,
        layout=layout,
        include_answers=include_answers,
        variant_idx=variant_idx,
        answers_only=answers_only,
        show_variant_number=show_variant_number,
    )
    pdf_bytes = render_variant_set_pdf(payload)
    await record_modification_event(
        session,
        user_id=user.id,
        event_type="export_pdf",
        task_id=vs.task_id,
        variant_set_id=variant_set_id,
        detail={
            "layout": layout,
            "include_answers": include_answers,
            "variant_idx": variant_idx,
            "answers_only": answers_only,
            "show_variant_number": show_variant_number,
        },
    )
    await session.commit()
    filename = _pdf_filename(
        variant_set_id,
        layout=layout,
        include_answers=include_answers,
        variant_idx=variant_idx,
        answers_only=answers_only,
    )

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{variant_set_id}/docx")
async def export_variant_set_docx(
    variant_set_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    layout: Annotated[ExportLayout, Query()] = "handout",
    include_answers: Annotated[bool, Query()] = True,
    show_variant_number: Annotated[bool, Query()] = True,
) -> Response:
    vs, payload = await _load_exportable_variant_set(
        session,
        variant_set_id,
        user.id,
        layout=layout,
        include_answers=include_answers,
        show_variant_number=show_variant_number,
    )
    docx_bytes = render_variant_set_docx(payload)
    await record_modification_event(
        session,
        user_id=user.id,
        event_type="export_docx",
        task_id=vs.task_id,
        variant_set_id=variant_set_id,
        detail={
            "layout": layout,
            "include_answers": include_answers,
            "show_variant_number": show_variant_number,
        },
    )
    await session.commit()
    filename = f"variants_{variant_set_id}.docx"

    return Response(
        content=docx_bytes,
        media_type=_DOCX_MEDIA,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{variant_set_id}/zip")
async def export_variant_set_zip(
    variant_set_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    include_answers: Annotated[bool, Query()] = False,
    show_variant_number: Annotated[bool, Query()] = True,
) -> Response:
    """One PDF per variant in a ZIP; optional separate answers.pdf inside."""
    vs, payload = await _load_exportable_variant_set(
        session,
        variant_set_id,
        user.id,
        layout="handout",
        include_answers=False,
        show_variant_number=show_variant_number,
    )
    if not payload["variants"]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="variant_set has no variants to export",
        )

    zip_bytes = render_variant_set_zip(payload, include_answers=include_answers)
    await record_modification_event(
        session,
        user_id=user.id,
        event_type="export_zip",
        task_id=vs.task_id,
        variant_set_id=variant_set_id,
        detail={
            "include_answers": include_answers,
            "show_variant_number": show_variant_number,
        },
    )
    await session.commit()
    filename = f"variants_{variant_set_id}_zip.zip"

    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
