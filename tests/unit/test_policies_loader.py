"""Unit tests for apps/api/policies — YAML load, extends merge, subject resolution."""

from __future__ import annotations

import pytest

from apps.api.policies import (
    discover_policy_stems,
    load_policy_document,
    resolve_policy_for_subject,
    resolve_policy_stem,
    strict_axes_for_policy,
    validate_all_policies,
)
from apps.api.policies.loader import _load_policy_document_cached


@pytest.mark.fast
def test_validate_all_policies_discovers_family_files() -> None:
    stems = discover_policy_stems()
    assert "_base" in stems
    assert "families/natural_science" in stems
    docs = validate_all_policies()
    names = {d.policy_name for d in docs}
    assert "base" in names
    assert "math" in names
    assert "english" in names
    assert "natural_science" in names
    assert "language_native" in names
    assert len(docs) == len(stems)
    for doc in docs:
        assert doc.policy_version == "1.0"
        assert doc.thresholds


@pytest.mark.fast
def test_load_policy_document_cached_returns_same_object() -> None:
    _load_policy_document_cached.cache_clear()
    first = load_policy_document("math")
    second = load_policy_document("math")
    assert first is second


def test_math_extends_base_thresholds() -> None:
    math_doc = load_policy_document("math")
    base_doc = load_policy_document("_base")
    assert math_doc.policy_name == "math"
    assert "steps" in math_doc.thresholds
    assert math_doc.thresholds["steps"]["max_delta"] == base_doc.thresholds["steps"]["max_delta"]
    assert "numeric_range_class" in math_doc.thresholds


@pytest.mark.fast
def test_english_has_cefr_threshold() -> None:
    doc = load_policy_document("english")
    assert doc.thresholds["cefr_level"]["type"] == "equality"
    assert doc.thresholds["lexical_complexity"]["text_length"]["max_delta"] == 0.40


@pytest.mark.fast
def test_natural_science_family_inherits_base_strict_axes_subset() -> None:
    doc = load_policy_document("families/natural_science")
    assert doc.policy_name == "natural_science"
    strict = strict_axes_for_policy(doc)
    assert "bloom_level" in strict
    assert "numeric_range_class" not in strict


@pytest.mark.fast
@pytest.mark.parametrize(
    ("subject", "expected_name"),
    [
        ("math", "math"),
        ("english", "english"),
        ("unknown", "base"),
        ("physics", "natural_science"),
        ("russian_language", "language_native"),
        ("history", "social_science"),
    ],
)
def test_resolve_policy_for_subject(subject: str, expected_name: str) -> None:
    ref = resolve_policy_for_subject(subject)
    assert ref.policy_name == expected_name
    assert ref.policy_version == "1.0"


@pytest.mark.fast
def test_resolve_policy_stem_prefers_subject_file_over_family() -> None:
    """Subject-specific override wins over method_family (plan selection order)."""
    from apps.api.policies import loader

    subjects_dir = loader.POLICIES_DIR / "subjects"
    subjects_dir.mkdir(exist_ok=True)
    override = subjects_dir / "physics.yaml"
    override.write_text(
        """
policy_name: physics
policy_version: "1.0"
extends: _base
description: Physics override
""".strip(),
        encoding="utf-8",
    )
    try:
        assert resolve_policy_stem("physics") == "subjects/physics"
        ref = resolve_policy_for_subject("physics")
        assert ref.policy_name == "physics"
    finally:
        override.unlink(missing_ok=True)
