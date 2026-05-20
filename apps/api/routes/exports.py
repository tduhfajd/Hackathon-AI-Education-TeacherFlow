"""Export routes — GET /exports/{variant_set_id}/pdf.

Day 7. Loads a completed VariantSet, shapes the payload for the
render_variant_set_pdf() module (Day 1), and streams the PDF bytes back
as application/pdf with Content-Disposition: attachment.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select

from apps.api.auth.dependencies import get_current_user
from apps.api.db.models import User, VariantSet
from apps.api.db.session import get_session
from apps.api.exports import render_variant_set_pdf
from apps.api.routes.tasks import load_owned_task

router = APIRouter(prefix="/exports", tags=["exports"])


@router.get("/{variant_set_id}/pdf")
async def export_variant_set_pdf(
    variant_set_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    vs = (await session.execute(
        select(VariantSet)
        .where(VariantSet.id == variant_set_id)
        .options(selectinload(VariantSet.variants))
    )).scalar_one_or_none()

    if vs is None:
        raise HTTPException(status_code=404, detail="variant_set not found")

    task = await load_owned_task(session, vs.task_id, user.id)

    if vs.status not in ("ok", "partial"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="variant_set is not ready for export",
        )

    sorted_variants = sorted(vs.variants, key=lambda v: v.idx)
    payload = {
        "title": task.title,
        "subject": task.subject,
        "policy_version": vs.policy_version,
        "variants": [
            {
                "idx": v.idx + 1,
                "content": v.content,
                "answer": v.answer or "",
            }
            for v in sorted_variants
        ],
    }

    pdf_bytes = render_variant_set_pdf(payload)
    filename = f"variants_{variant_set_id}.pdf"

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
