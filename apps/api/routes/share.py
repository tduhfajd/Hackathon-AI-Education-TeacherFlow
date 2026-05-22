"""Share links — create read-only public URLs for variant sets.

Day 8. ``POST /share_links`` (auth) creates a slug; ``GET /share/{slug}`` is
public and returns handout data without user PII (email, user id).
"""

from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from apps.api.auth.dependencies import get_current_user
from apps.api.config import get_settings
from apps.api.db.models import ShareLink, User, VariantSet
from apps.api.db.session import get_session
from apps.api.exports.html_sanitize import sanitize_html
from apps.api.exports.text_format import format_plain_text_to_html
from apps.api.pipeline.variant_readiness import variant_set_ready_for_export
from apps.api.routes.tasks import load_owned_task

router = APIRouter(tags=["share"])

_DEFAULT_TTL_DAYS = 30


def _as_utc(dt: datetime) -> datetime:
    """Normalize DB datetimes for comparison (SQLite tests may return naive)."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _is_expired(expires_at: datetime | None) -> bool:
    if expires_at is None:
        return False
    return _as_utc(expires_at) < datetime.now(UTC)


class CreateShareLinkRequest(BaseModel):
    variant_set_id: int
    ttl_days: int | None = Field(default=_DEFAULT_TTL_DAYS, ge=1, le=365)


class CreateShareLinkResponse(BaseModel):
    slug: str
    url: str
    expires_at: datetime | None


class PublicVariantResponse(BaseModel):
    idx: int
    content: str
    content_html: str | None = None
    answer: str | None


class PublicShareResponse(BaseModel):
    title: str
    subject: str
    policy_version: str
    original_text: str
    original_text_html: str | None = None
    variants: list[PublicVariantResponse]
    view_count: int


def _new_slug() -> str:
    return secrets.token_urlsafe(16)[:32]


@router.post("/share_links", status_code=status.HTTP_201_CREATED)
async def create_share_link(
    body: CreateShareLinkRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> CreateShareLinkResponse:
    vs = (await session.execute(
        select(VariantSet)
        .where(VariantSet.id == body.variant_set_id)
        .options(selectinload(VariantSet.variants))
    )).scalar_one_or_none()

    if vs is None:
        raise HTTPException(status_code=404, detail="variant_set not found")

    await load_owned_task(session, vs.task_id, user.id)

    if not variant_set_ready_for_export(vs.status, list(vs.variants)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="variant_set is not ready for sharing",
        )

    expires_at: datetime | None = None
    if body.ttl_days is not None:
        expires_at = datetime.now(UTC) + timedelta(days=body.ttl_days)

    slug = _new_slug()
    link = ShareLink(
        variant_set_id=vs.id,
        slug=slug,
        expires_at=expires_at,
        is_public_readonly=True,
    )
    session.add(link)
    await session.commit()

    settings = get_settings()
    base = settings.public_share_url.rstrip("/")
    return CreateShareLinkResponse(
        slug=slug,
        url=f"{base}/{slug}",
        expires_at=expires_at,
    )


@router.get("/share/{slug}")
async def get_public_share(
    slug: str,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> PublicShareResponse:
    result = await session.execute(
        select(ShareLink)
        .where(ShareLink.slug == slug)
        .options(
            selectinload(ShareLink.variant_set).selectinload(VariantSet.variants),
            selectinload(ShareLink.variant_set).selectinload(VariantSet.task),
        )
    )
    link = result.scalar_one_or_none()
    if link is None:
        raise HTTPException(status_code=404, detail="share link not found")

    if _is_expired(link.expires_at):
        raise HTTPException(status_code=410, detail="share link expired")

    vs = link.variant_set
    if not variant_set_ready_for_export(vs.status, list(vs.variants)):
        raise HTTPException(status_code=404, detail="variant set unavailable")

    link.view_count += 1
    await session.commit()

    task = vs.task
    sorted_variants = sorted(vs.variants, key=lambda v: v.idx)
    ref_html = (
        sanitize_html(task.original_text_html)
        if task.original_text_html
        else format_plain_text_to_html(task.original_text)
    )
    return PublicShareResponse(
        title=task.title,
        subject=task.subject,
        policy_version=vs.policy_version,
        original_text=task.original_text,
        original_text_html=ref_html,
        variants=[
            PublicVariantResponse(
                idx=v.idx + 1,
                content=v.content,
                content_html=(
                    sanitize_html(v.content_html)
                    if v.content_html
                    else format_plain_text_to_html(v.content)
                ),
                answer=v.answer,
            )
            for v in sorted_variants
        ],
        view_count=link.view_count,
    )
