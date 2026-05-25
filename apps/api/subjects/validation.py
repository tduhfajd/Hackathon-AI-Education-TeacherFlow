"""HTTP-facing validation helpers for task subject + grade + course."""

from __future__ import annotations

from fastapi import HTTPException, status

from apps.api.subjects.loader import get_catalog, get_subject, validate_subject_grade_course
from apps.api.subjects.rollout import (
    DEMO_SUBJECT_SLUGS,
    subject_catalog_enabled,
    subjects_all_enabled,
)


def resolve_task_subject_fields(
    subject: str,
    grade_level: int | None,
    course_slug: str | None,
) -> tuple[str, str | None, int | None, str | None]:
    """Normalize subject slug and validate grade/course against catalog.

    Returns (canonical_subject, catalog_version, grade_level, course_slug).
    Raises HTTP 422 with Russian detail messages on failure.
    """
    if not subject_catalog_enabled():
        canonical = subject.strip().lower()
        if canonical not in DEMO_SUBJECT_SLUGS:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Выберите предмет из списка",
            )
        catalog_version = None
        return canonical, catalog_version, grade_level, (course_slug or "").strip().lower() or None

    entry = get_subject(subject)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Выберите предмет из списка",
        )
    canonical = entry.slug
    if not subjects_all_enabled() and canonical not in DEMO_SUBJECT_SLUGS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Выберите предмет из списка",
        )
    normalized_course = (course_slug or "").strip().lower() or None
    ok, msg = validate_subject_grade_course(
        canonical,
        grade_level,
        normalized_course,
    )
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=msg or "Некорректный предмет или класс",
        )
    catalog_version = get_catalog().catalog_version
    return canonical, catalog_version, grade_level, normalized_course
