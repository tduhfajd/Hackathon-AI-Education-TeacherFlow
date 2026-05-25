"""Public feature flags for web clients (no auth required)."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from apps.api.config import get_settings
from apps.api.subjects.rollout import DEMO_SUBJECT_SLUGS, validated_method_families

router = APIRouter(prefix="/config", tags=["config"])


class PublicConfigResponse(BaseModel):
    subject_catalog_enabled: bool
    subjects_all_enabled: bool
    demo_subject_slugs: list[str] = Field(
        default_factory=lambda: sorted(DEMO_SUBJECT_SLUGS)
    )
    validated_method_families: list[str] = Field(
        default_factory=lambda: sorted(validated_method_families())
    )


@router.get("/public", response_model=PublicConfigResponse, summary="Public feature flags")
async def public_config() -> PublicConfigResponse:
    settings = get_settings()
    return PublicConfigResponse(
        subject_catalog_enabled=settings.subject_catalog_enabled,
        subjects_all_enabled=settings.subjects_all_enabled,
        validated_method_families=sorted(validated_method_families()),
    )
