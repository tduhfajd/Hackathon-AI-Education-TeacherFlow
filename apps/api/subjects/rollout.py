"""Feature flags and rollout filters for the 2026 subject catalog."""

from __future__ import annotations

from apps.api.config import get_settings
from apps.api.subjects.schemas import SubjectEntry

DEMO_SUBJECT_SLUGS = frozenset({"math", "english"})

# Method families with blocking goldset / hackathon-grade pipeline quality.
VALIDATED_METHOD_FAMILIES = frozenset({"math", "language_foreign"})


def subject_catalog_enabled() -> bool:
    return get_settings().subject_catalog_enabled


def subjects_all_enabled() -> bool:
    return get_settings().subjects_all_enabled


def subjects_report_only_goldset() -> bool:
    return get_settings().subjects_report_only_goldset


def filter_subjects_for_rollout(subjects: list[SubjectEntry]) -> list[SubjectEntry]:
    """When all-subjects rollout is off, expose only demo-quality slugs."""
    if subjects_all_enabled():
        return subjects
    return [s for s in subjects if s.slug in DEMO_SUBJECT_SLUGS]


def is_demo_subject(slug: str) -> bool:
    return slug in DEMO_SUBJECT_SLUGS


def validated_method_families() -> frozenset[str]:
    return VALIDATED_METHOD_FAMILIES


def is_validated_method_family(method_family: str) -> bool:
    return method_family in VALIDATED_METHOD_FAMILIES
