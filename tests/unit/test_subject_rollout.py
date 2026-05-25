"""Subject catalog rollout flags."""

from __future__ import annotations

import pytest
from fastapi import HTTPException

from apps.api.config import get_settings
from apps.api.subjects.loader import get_catalog
from apps.api.subjects.rollout import (
    filter_subjects_for_rollout,
    validated_method_families,
)
from apps.api.subjects.validation import resolve_task_subject_fields

pytestmark = pytest.mark.fast


@pytest.fixture(autouse=True)
def _clear_settings_cache() -> None:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_subjects_all_enabled_defaults_false(monkeypatch: pytest.MonkeyPatch) -> None:
    """Code default is False; developer .env may override — stub settings for that."""
    from apps.api.config import Settings
    from apps.api.subjects import rollout as rollout_mod

    stub = Settings.model_construct(subjects_all_enabled=False)
    monkeypatch.setattr(rollout_mod, "get_settings", lambda: stub)
    assert rollout_mod.subjects_all_enabled() is False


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


def test_resolve_task_rejects_non_demo_when_all_subjects_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    get_settings.cache_clear()
    monkeypatch.setenv("SUBJECT_CATALOG_ENABLED", "1")
    monkeypatch.setenv("SUBJECTS_ALL_ENABLED", "0")
    with pytest.raises(HTTPException) as exc_info:
        resolve_task_subject_fields("physics", 8, None)
    assert exc_info.value.status_code == 422
    assert exc_info.value.detail == "Выберите предмет из списка"


def test_resolve_task_accepts_demo_when_all_subjects_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    get_settings.cache_clear()
    monkeypatch.setenv("SUBJECT_CATALOG_ENABLED", "1")
    monkeypatch.setenv("SUBJECTS_ALL_ENABLED", "0")
    slug, _, grade, _ = resolve_task_subject_fields("english", 6, None)
    assert slug == "english"
    assert grade == 6


def test_resolve_task_accepts_non_demo_when_all_subjects_enabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    get_settings.cache_clear()
    monkeypatch.setenv("SUBJECT_CATALOG_ENABLED", "1")
    monkeypatch.setenv("SUBJECTS_ALL_ENABLED", "1")
    slug, _, grade, _ = resolve_task_subject_fields("physics", 8, None)
    assert slug == "physics"
    assert grade == 8


def test_validated_method_families_includes_demo_families() -> None:
    families = validated_method_families()
    assert "math" in families
    assert "language_foreign" in families
