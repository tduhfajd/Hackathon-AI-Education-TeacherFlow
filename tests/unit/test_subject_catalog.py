"""Unit tests for apps/api/subjects — YAML catalog load and grade filtering."""

from __future__ import annotations

import pytest

from apps.api.subjects import (
    clear_catalog_cache,
    get_catalog,
    get_subject,
    load_catalog,
    subject_available_in_grade,
    subjects_for_grade,
    validate_subject_grade_course,
)
from apps.api.subjects.loader import SubjectCatalogError


@pytest.fixture(autouse=True)
def _fresh_catalog() -> None:
    clear_catalog_cache()
    yield
    clear_catalog_cache()


@pytest.mark.fast
def test_load_catalog_has_version_and_sources() -> None:
    catalog = load_catalog()
    assert catalog.catalog_version == "2026.1"
    assert len(catalog.source_basis) >= 3
    assert len(catalog.subjects) >= 20


@pytest.mark.fast
def test_subject_slugs_are_unique() -> None:
    catalog = load_catalog()
    slugs = [s.slug for s in catalog.subjects]
    assert len(slugs) == len(set(slugs))


@pytest.mark.fast
def test_required_conditional_subjects_present() -> None:
    catalog = load_catalog()
    by_slug = {s.slug: s for s in catalog.subjects}
    assert by_slug["dnkr"].required_status == "required_transition"
    assert by_slug["obzr"].method_family == "safety"
    assert by_slug["orkse"].slug == "orkse"
    assert by_slug["individual_project"].method_family == "project"
    assert by_slug["native_language"].required_status == "conditional"
    assert by_slug["elective_profile"].required_status == "profile_or_choice"


@pytest.mark.fast
def test_legacy_math_and_english_in_catalog() -> None:
    assert get_subject("math") is not None
    assert get_subject("english") is not None


@pytest.mark.fast
def test_math_courses_available_in_grade_8() -> None:
    math = get_subject("math")
    assert math is not None
    assert subject_available_in_grade(math, 8, course_slug="algebra")
    assert subject_available_in_grade(math, 8, course_slug="geometry")


@pytest.mark.fast
def test_subjects_for_grade_6_includes_biology_not_physics() -> None:
    slugs = {s.slug for s in subjects_for_grade(6)}
    assert "biology" in slugs
    assert "geography" in slugs
    assert "physics" not in slugs
    assert "chemistry" not in slugs


@pytest.mark.fast
def test_subjects_for_grade_8_includes_physics_chemistry_obzr() -> None:
    slugs = {s.slug for s in subjects_for_grade(8)}
    assert "physics" in slugs
    assert "chemistry" in slugs
    assert "obzr" in slugs


@pytest.mark.fast
def test_subjects_for_grade_4_includes_orkse() -> None:
    slugs = {s.slug for s in subjects_for_grade(4)}
    assert "orkse" in slugs
    assert "world_around" in slugs


@pytest.mark.fast
def test_validate_physics_wrong_grade() -> None:
    ok, msg = validate_subject_grade_course("physics", 5)
    assert ok is False
    assert msg is not None


@pytest.mark.fast
def test_validate_physics_grade_8_ok() -> None:
    ok, msg = validate_subject_grade_course("physics", 8)
    assert ok is True
    assert msg is None


@pytest.mark.fast
def test_validate_unknown_subject() -> None:
    ok, msg = validate_subject_grade_course("quantum_poetry", 9)
    assert ok is False


@pytest.mark.fast
def test_duplicate_slug_rejected(tmp_path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text(
        "catalog_version: '0'\nsource_basis: ['x']\nsubjects:\n"
        "  - {slug: a, label: A, education_levels: [noo], grades: [1], "
        "required_status: required, method_family: generic}\n"
        "  - {slug: a, label: B, education_levels: [noo], grades: [2], "
        "required_status: required, method_family: generic}\n",
        encoding="utf-8",
    )
    with pytest.raises(SubjectCatalogError, match="duplicate"):
        load_catalog(path=bad)


@pytest.mark.fast
def test_get_catalog_cached() -> None:
    first = get_catalog()
    second = get_catalog()
    assert first is second
