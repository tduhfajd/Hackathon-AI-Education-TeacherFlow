"""Load and validate the versioned school subject catalog from YAML."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from apps.api.subjects.schemas import (
    ALLOWED_REQUIRED_STATUSES,
    MAX_GRADE,
    MIN_GRADE,
    SubjectCatalog,
    SubjectEntry,
)

CATALOG_PATH = Path(__file__).resolve().parent / "catalog.yaml"


class SubjectCatalogError(ValueError):
    """Raised when catalog.yaml fails structural validation."""


def _validate_catalog_raw(raw: dict[str, Any]) -> SubjectCatalog:
    if not raw.get("source_basis"):
        raise SubjectCatalogError("source_basis must be non-empty")
    subjects_raw = raw.get("subjects")
    if not isinstance(subjects_raw, list) or not subjects_raw:
        raise SubjectCatalogError("subjects must be a non-empty list")

    catalog = SubjectCatalog.model_validate(raw)
    slugs: set[str] = set()
    for entry in catalog.subjects:
        if entry.slug in slugs:
            raise SubjectCatalogError(f"duplicate subject slug: {entry.slug!r}")
        slugs.add(entry.slug)
        if entry.required_status not in ALLOWED_REQUIRED_STATUSES:
            raise SubjectCatalogError(
                f"subject {entry.slug!r}: invalid required_status {entry.required_status!r}"
            )
        for alias in entry.legacy_aliases:
            if alias in slugs:
                raise SubjectCatalogError(
                    f"legacy alias {alias!r} collides with subject slug for {entry.slug!r}"
                )
    return catalog


def load_catalog(*, path: Path | None = None) -> SubjectCatalog:
    """Load catalog from disk; validates structure on every read."""
    catalog_path = path or CATALOG_PATH
    if not catalog_path.is_file():
        raise FileNotFoundError(f"subject catalog not found: {catalog_path}")
    raw = yaml.safe_load(catalog_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise SubjectCatalogError(f"{catalog_path.name} must be a YAML mapping")
    return _validate_catalog_raw(raw)


@lru_cache(maxsize=1)
def get_catalog() -> SubjectCatalog:
    """Cached catalog for hot path (API, task validation)."""
    return load_catalog()


def clear_catalog_cache() -> None:
    """Clear cache after catalog edits in tests."""
    get_catalog.cache_clear()


def get_subject(slug: str, *, catalog: SubjectCatalog | None = None) -> SubjectEntry | None:
    normalized = (slug or "").strip().lower()
    if not normalized:
        return None
    cat = catalog or get_catalog()
    for entry in cat.subjects:
        if entry.slug == normalized:
            return entry
        if normalized in entry.legacy_aliases:
            return entry
    return None


def resolve_subject_slug(slug: str, *, catalog: SubjectCatalog | None = None) -> str | None:
    """Map legacy alias (e.g. from old tasks) to canonical catalog slug."""
    entry = get_subject(slug, catalog=catalog)
    return entry.slug if entry else None


def _grade_in_subject_or_courses(entry: SubjectEntry, grade: int) -> bool:
    if grade in entry.grades:
        return True
    return any(grade in course.grades for course in entry.courses)


def subject_available_in_grade(
    entry: SubjectEntry,
    grade: int,
    *,
    course_slug: str | None = None,
) -> bool:
    if grade < MIN_GRADE or grade > MAX_GRADE:
        return False
    if course_slug is None:
        return _grade_in_subject_or_courses(entry, grade)
    if not _grade_in_subject_or_courses(entry, grade):
        return False
    normalized_course = course_slug.strip().lower()
    for course in entry.courses:
        if course.slug == normalized_course and grade in course.grades:
            return True
    return False


def subjects_for_grade(
    grade: int,
    *,
    catalog: SubjectCatalog | None = None,
) -> list[SubjectEntry]:
    if grade < MIN_GRADE or grade > MAX_GRADE:
        return []
    cat = catalog or get_catalog()
    return [s for s in cat.subjects if _grade_in_subject_or_courses(s, grade)]


def validate_subject_grade_course(
    subject_slug: str,
    grade: int | None,
    course_slug: str | None = None,
    *,
    catalog: SubjectCatalog | None = None,
) -> tuple[bool, str | None]:
    """Return (ok, error_message). grade=None skips grade check (legacy tasks)."""
    entry = get_subject(subject_slug, catalog=catalog)
    if entry is None:
        return False, "Выберите предмет из списка"
    if grade is None:
        return True, None
    if not subject_available_in_grade(entry, grade, course_slug=course_slug):
        if course_slug:
            return False, "Этот курс не изучается в выбранном классе"
        return False, "Этот предмет не изучается в выбранном классе"
    return True, None
