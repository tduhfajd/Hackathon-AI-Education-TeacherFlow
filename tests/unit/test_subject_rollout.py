"""Subject catalog rollout flags."""

from __future__ import annotations

import pytest

from apps.api.config import get_settings
from apps.api.subjects.loader import get_catalog
from apps.api.subjects.rollout import filter_subjects_for_rollout
from apps.api.subjects.validation import resolve_task_subject_fields

pytestmark = pytest.mark.fast


@pytest.fixture(autouse=True)
def _clear_settings_cache() -> None:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_filter_subjects_demo_only(monkeypatch: pytest.MonkeyPatch) -> None:
    get_settings.cache_clear()
    monkeypatch.setenv("SUBJECTS_ALL_ENABLED", "0")
    catalog = get_catalog()
    filtered = filter_subjects_for_rollout(catalog.subjects)
    slugs = {s.slug for s in filtered}
    assert slugs <= {"math", "english"}
    assert "math" in slugs


def test_resolve_task_when_catalog_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    get_settings.cache_clear()
    monkeypatch.setenv("SUBJECT_CATALOG_ENABLED", "0")
    slug, _, grade, course = resolve_task_subject_fields("math", 6, None)
    assert slug == "math"
    assert grade == 6
    assert course is None
