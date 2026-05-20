"""Export routes — PDF and DOCX handouts for completed variant sets.

Day 7: PDF. Day 8: DOCX.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from apps.api.auth.dependencies import get_current_user
from apps.api.db.models import User, VariantSet
from apps.api.db.session import get_session
from apps.api.exports import render_variant_set_docx, render_variant_set_pdf
from apps.api.exports.payload import build_variant_set_export_payload
from apps.api.routes.tasks import load_owned_task

router = APIRouter(prefix="/exports", tags=["exports"])

_DOCX_MEDIA = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
)


async def _load_exportable_variant_set(
    session: AsyncSession,
    variant_set_id: int,
    user_id: int,
) -> tuple[VariantSet, dict]:
    vs = (await session.execute(
        select(VariantSet)
        .where(VariantSet.id == variant_set_id)
        .options(selectinload(VariantSet.variants))
    )).scalar_one_or_none()

    if vs is None:
        raise HTTPException(status_code=404, detail="variant_set not found")

    task = await load_owned_task(session, vs.task_id, user_id)

    if vs.status not in ("ok", "partial"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="variant_set is not ready for export",
        )

    return vs, build_variant_set_export_payload(task, vs)


@router.get("/{variant_set_id}/pdf")
async def export_variant_set_pdf(
    variant_set_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    _vs, payload = await _load_exportable_variant_set(session, variant_set_id, user.id)
    pdf_bytes = render_variant_set_pdf(payload)
    filename = f"variants_{variant_set_id}.pdf"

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
) -> Response:
    _vs, payload = await _load_exportable_variant_set(session, variant_set_id, user.id)
    docx_bytes = render_variant_set_docx(payload)
    filename = f"variants_{variant_set_id}.docx"

    return Response(
        content=docx_bytes,
        media_type=_DOCX_MEDIA,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
