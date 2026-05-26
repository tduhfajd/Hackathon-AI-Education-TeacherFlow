"""Goldset matrix discovery and tier filtering."""

from __future__ import annotations

import pytest

from apps.api.eval.goldset_matrix import (
    collect_goldset_entries,
    filter_entries_by_tier,
    resolve_tier,
)

pytestmark = pytest.mark.fast


def test_collect_includes_math_and_english_dirs() -> None:
    entries = collect_goldset_entries()
    dirs = {e.subject_dir for e in entries}
    assert "math" in dirs
    assert "english" in dirs
    assert len(entries) >= 50


def test_every_catalog_subject_has_goldset_dir() -> None:
    from apps.api.subjects import get_catalog

    catalog_slugs = {s.slug for s in get_catalog().subjects}
    dirs = {e.subject_dir for e in collect_goldset_entries()}
    assert catalog_slugs == dirs


def test_smoke_tier_one_per_method_family() -> None:
    all_entries = collect_goldset_entries()
    smoke = filter_entries_by_tier(all_entries, "smoke")
    families = {e.method_family for e in smoke}
    assert len(smoke) == len(families)
    expected = {
        "math",
        "language_foreign",
        "language_native",
        "literature",
        "social_science",
        "natural_science",
        "informatics",
        "arts",
        "technology",
        "physical_education",
        "safety",
        "project",
        "generic",
    }
    assert families == expected


def test_blocking_subject_dirs_covers_full_catalog() -> None:
    from apps.api.eval.goldset_matrix import blocking_subject_dirs
    from apps.api.subjects import get_catalog

    catalog_slugs = {s.slug for s in get_catalog().subjects}
    assert blocking_subject_dirs() == catalog_slugs


def test_coverage_tier_only_blocking_dirs() -> None:
    from apps.api.eval.goldset_matrix import blocking_subject_dirs

    all_entries = collect_goldset_entries()
    coverage = filter_entries_by_tier(all_entries, "coverage")
    blocking = blocking_subject_dirs()
    assert all(e.subject_dir in blocking for e in coverage)
    assert len(coverage) == len(all_entries)


def test_strict_tier_equals_all_entries() -> None:
    all_entries = collect_goldset_entries()
    strict = filter_entries_by_tier(all_entries, "strict")
    assert len(strict) == len(all_entries)


def test_resolve_tier_defaults_to_coverage() -> None:
    assert resolve_tier(None, env={}) == "coverage"


def test_math_entries_map_to_math_family() -> None:
    entries = [e for e in collect_goldset_entries() if e.subject_dir == "math"]
    assert entries
    assert all(e.method_family == "math" for e in entries)


def test_english_entries_map_to_language_foreign() -> None:
    entries = [e for e in collect_goldset_entries() if e.subject_dir == "english"]
    assert entries
    assert all(e.method_family == "language_foreign" for e in entries)


def test_russian_language_dir_discovered() -> None:
    entries = [
        e for e in collect_goldset_entries() if e.subject_dir == "russian_language"
    ]
    assert len(entries) == 6
    assert all(e.yaml_subject == "russian_language" for e in entries)
    assert all(e.method_family == "language_native" for e in entries)


def test_smoke_pins_language_native_to_r02() -> None:
    all_entries = collect_goldset_entries()
    smoke = filter_entries_by_tier(all_entries, "smoke")
    native = next(e for e in smoke if e.method_family == "language_native")
    assert native.entry_id == "r02-spelling-stress"


def test_smoke_pins_arts_to_mu02_mc() -> None:
    all_entries = collect_goldset_entries()
    smoke = filter_entries_by_tier(all_entries, "smoke")
    arts = next(e for e in smoke if e.method_family == "arts")
    assert arts.entry_id == "mu02-note-duration-choice"


def test_smoke_pins_natural_science_to_b01() -> None:
    all_entries = collect_goldset_entries()
    smoke = filter_entries_by_tier(all_entries, "smoke")
    entry = next(e for e in smoke if e.method_family == "natural_science")
    assert entry.entry_id == "b01-kingdom-fungi"


def test_smoke_pins_social_science_to_h01() -> None:
    all_entries = collect_goldset_entries()
    smoke = filter_entries_by_tier(all_entries, "smoke")
    entry = next(e for e in smoke if e.method_family == "social_science")
    assert entry.entry_id == "h01-event-order"


def test_physics_dir_discovered() -> None:
    entries = [e for e in collect_goldset_entries() if e.subject_dir == "physics"]
    assert len(entries) == 1
    assert entries[0].entry_id == "p01-density-choice"
