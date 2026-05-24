"""Share links — read-only public URLs for a single variant card (student handout).

``POST /variants/{variant_id}/share_links`` (auth) creates a slug.
``GET /share/{slug}`` is public — one variant, no answer, no reference task.
Legacy ``POST /share_links`` (whole variant_set) is deprecated (410).
"""

from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from apps.api.auth.dependencies import get_current_user
from apps.api.config import get_settings
from apps.api.db.models import (
    SHARE_KIND_VARIANT_CARD,
    AssignmentRow,
    ShareLink,
    User,
    Variant,
    VariantSet,
)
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


def _new_slug() -> str:
    return secrets.token_urlsafe(16)[:32]


def _share_url(slug: str) -> str:
    settings = get_settings()
    base = settings.public_share_url.rstrip("/")
    return f"{base}/{slug}"


class CreateShareLinkResponse(BaseModel):
    slug: str
    url: str
    expires_at: datetime | None


class PublicVariantCardResponse(BaseModel):
    kind: Literal["variant_card"] = "variant_card"
    title: str
    subject: str
    variant_index: int
    student_label: str | None = None
    content: str
    content_html: str | None = None
    view_count: int


class PublicVariantResponse(BaseModel):
    idx: int
    content: str
    content_html: str | None = None


class PublicShareLegacyResponse(BaseModel):
    kind: Literal["variant_set_legacy"] = "variant_set_legacy"
    title: str
    subject: str
    variants: list[PublicVariantResponse]
    view_count: int
    deprecated_notice: str = (
        "Устаревший формат ссылки: показаны все варианты без ответов. "
        "Попросите учителя отправить персональную ссылку на ваш вариант."
    )


async def _load_owned_assignment_row(
    session: AsyncSession,
    row_id: int,
    user_id: int,
) -> AssignmentRow:
    row = (
        await session.execute(
            select(AssignmentRow)
            .where(AssignmentRow.id == row_id)
            .options(
                selectinload(AssignmentRow.member),
                selectinload(AssignmentRow.assignment),
                selectinload(AssignmentRow.variant)
                .selectinload(Variant.variant_set)
                .selectinload(VariantSet.variants),
                selectinload(AssignmentRow.variant)
                .selectinload(Variant.variant_set)
                .selectinload(VariantSet.task),
            )
        )
    ).scalar_one_or_none()
    if row is None or row.assignment.user_id != user_id:
        raise HTTPException(status_code=404, detail="assignment row not found")
    return row


async def _load_owned_variant(
    session: AsyncSession,
    variant_id: int,
    user_id: int,
) -> Variant:
    row = (
        await session.execute(
            select(Variant)
            .where(Variant.id == variant_id)
            .options(
                selectinload(Variant.variant_set).selectinload(VariantSet.variants),
                selectinload(Variant.variant_set).selectinload(VariantSet.task),
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="variant not found")
    await load_owned_task(session, row.variant_set.task_id, user_id)
    return row


def _variant_content_html(variant: Variant) -> str:
    if variant.content_html:
        return sanitize_html(variant.content_html)
    return format_plain_text_to_html(variant.content)


@router.post("/share_links", status_code=status.HTTP_410_GONE)
async def create_share_link_deprecated() -> None:
    raise HTTPException(
        status_code=status.HTTP_410_GONE,
        detail=(
            "Sharing the whole variant set is no longer supported. "
            "Create a link from a single variant card instead."
        ),
    )


async def _create_variant_card_share_link_record(
    session: AsyncSession,
    *,
    vs: VariantSet,
    variant: Variant,
    assignment_row_id: int | None = None,
    ttl_days: int | None = _DEFAULT_TTL_DAYS,
) -> CreateShareLinkResponse:
    if not variant_set_ready_for_export(vs.status, list(vs.variants)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="variant_set is not ready for sharing",
        )

    expires_at: datetime | None = None
    if ttl_days is not None:
        expires_at = datetime.now(UTC) + timedelta(days=ttl_days)

    slug = _new_slug()
    link = ShareLink(
        variant_set_id=vs.id,
        variant_id=variant.id,
        assignment_row_id=assignment_row_id,
        share_kind=SHARE_KIND_VARIANT_CARD,
        include_answers=False,
        slug=slug,
        expires_at=expires_at,
        is_public_readonly=True,
    )
    session.add(link)
    await session.commit()

    return CreateShareLinkResponse(
        slug=slug,
        url=_share_url(slug),
        expires_at=expires_at,
    )


@router.post(
    "/variants/{variant_id}/share_links",
    status_code=status.HTTP_201_CREATED,
)
async def create_variant_card_share_link(
    variant_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    ttl_days: int | None = _DEFAULT_TTL_DAYS,
) -> CreateShareLinkResponse:
    variant = await _load_owned_variant(session, variant_id, user.id)
    return await _create_variant_card_share_link_record(
        session,
        vs=variant.variant_set,
        variant=variant,
        ttl_days=ttl_days,
    )


@router.post(
    "/assignment_rows/{row_id}/share_links",
    status_code=status.HTTP_201_CREATED,
)
async def create_assignment_row_share_link(
    row_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    ttl_days: int | None = _DEFAULT_TTL_DAYS,
) -> CreateShareLinkResponse:
    row = await _load_owned_assignment_row(session, row_id, user.id)
    if not row.remote:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="share links are only for remote assignment rows",
        )
    variant = row.variant
    vs = variant.variant_set
    if variant.id != row.variant_id:
        raise HTTPException(status_code=404, detail="variant not found")
    return await _create_variant_card_share_link_record(
        session,
        vs=vs,
        variant=variant,
        assignment_row_id=row.id,
        ttl_days=ttl_days,
    )


@router.get("/share/{slug}")
async def get_public_share(
    slug: str,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> PublicVariantCardResponse | PublicShareLegacyResponse:
    result = await session.execute(
        select(ShareLink)
        .where(ShareLink.slug == slug)
        .options(
            selectinload(ShareLink.variant),
            selectinload(ShareLink.assignment_row).selectinload(AssignmentRow.member),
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

    if link.share_kind == SHARE_KIND_VARIANT_CARD:
        variant = link.variant
        if variant is None:
            raise HTTPException(status_code=404, detail="share link variant missing")
        student_label = None
        if link.assignment_row and link.assignment_row.member:
            student_label = link.assignment_row.member.display_name
        return PublicVariantCardResponse(
            title=task.title,
            subject=task.subject,
            variant_index=variant.idx + 1,
            student_label=student_label,
            content=variant.content,
            content_html=_variant_content_html(variant),
            view_count=link.view_count,
        )

    # Legacy whole-set links: no answers, no reference — variants only.
    sorted_variants = sorted(vs.variants, key=lambda v: v.idx)
    return PublicShareLegacyResponse(
        title=task.title,
        subject=task.subject,
        variants=[
            PublicVariantResponse(
                idx=v.idx + 1,
                content=v.content,
                content_html=(
                    sanitize_html(v.content_html)
                    if v.content_html
                    else format_plain_text_to_html(v.content)
                ),
            )
            for v in sorted_variants
        ],
        view_count=link.view_count,
    )
