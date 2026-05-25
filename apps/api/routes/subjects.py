"""Subject catalog API — canonical list of RF school subjects by grade."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query

from apps.api.subjects import get_catalog, subjects_for_grade
from apps.api.subjects.schemas import SubjectCatalogResponse, SubjectEntry

router = APIRouter(prefix="/subjects", tags=["subjects"])


@router.get(
    "/catalog",
    response_model=SubjectCatalogResponse,
    summary="School subject catalog (2026)",
)
async def get_subject_catalog(
    grade: Annotated[
        int | None,
        Query(ge=1, le=11, description="Filter subjects available in this grade"),
    ] = None,
) -> SubjectCatalogResponse:
    catalog = get_catalog()
    subjects: list[SubjectEntry] = (
        subjects_for_grade(grade, catalog=catalog) if grade is not None else catalog.subjects
    )
    return SubjectCatalogResponse(
        catalog_version=catalog.catalog_version,
        source_basis=catalog.source_basis,
        subjects=subjects,
    )
