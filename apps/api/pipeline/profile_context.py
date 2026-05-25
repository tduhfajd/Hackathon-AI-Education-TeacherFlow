"""Apply authoritative task metadata to analyzer profiles."""

from __future__ import annotations

from typing import Any

from apps.api.pipeline.schemas import AnalyzerOutput
from apps.api.subjects.loader import get_subject, resolve_subject_slug

_LEGACY_DEMO_SUBJECTS = frozenset({"math", "english"})


def apply_task_subject_context(
    profile: AnalyzerOutput,
    *,
    task_subject: str | None,
    grade_level: int | None = None,
    course_slug: str | None = None,
) -> AnalyzerOutput:
    """Merge task row subject/grade/course into the LLM profile.

    Task metadata wins over analyzer guesses for catalog subjects and when the
    LLM returns ``unknown``. Re-validates so cross-axis rules stay enforced.
    """
    updates: dict[str, Any] = {}
    if grade_level is not None:
        updates["grade_level"] = grade_level
    if course_slug:
        updates["course_slug"] = course_slug

    if task_subject:
        slug = resolve_subject_slug(task_subject)
        entry = get_subject(slug) if slug else None
        if entry is not None:
            updates["subject"] = entry.slug
            updates["method_family"] = entry.method_family
        elif slug in _LEGACY_DEMO_SUBJECTS:
            updates["subject"] = slug
        elif slug:
            updates["subject"] = slug

    if not updates:
        return profile
    merged = profile.model_copy(update=updates)
    return AnalyzerOutput.model_validate(merged.model_dump())
