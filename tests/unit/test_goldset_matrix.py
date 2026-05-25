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
    assert len(entries) >= 26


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


def test_coverage_tier_only_blocking_dirs() -> None:
    all_entries = collect_goldset_entries()
    coverage = filter_entries_by_tier(all_entries, "coverage")
    blocking = {"math", "english"}
    assert all(e.subject_dir in blocking for e in coverage)
    assert len(coverage) == sum(1 for e in all_entries if e.subject_dir in blocking)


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
    assert len(entries) == 5
    assert all(e.yaml_subject == "russian_language" for e in entries)
    assert all(e.method_family == "language_native" for e in entries)
