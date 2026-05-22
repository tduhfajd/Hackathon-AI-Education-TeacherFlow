"""Append-only audit events for teacher actions."""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.db.models import ModificationEvent


async def record_modification_event(
    session: AsyncSession,
    *,
    user_id: int,
    event_type: str,
    task_id: int | None = None,
    variant_set_id: int | None = None,
    variant_id: int | None = None,
    detail: dict[str, Any] | None = None,
) -> None:
    session.add(
        ModificationEvent(
            user_id=user_id,
            task_id=task_id,
            variant_set_id=variant_set_id,
            variant_id=variant_id,
            event_type=event_type,
            detail_json=detail or {},
        )
    )
