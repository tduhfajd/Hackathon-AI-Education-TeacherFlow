"""Unit tests for apps/api/policies — YAML load, extends merge, subject resolution."""

from __future__ import annotations

import pytest

from apps.api.policies import (
    load_policy_document,
    resolve_policy_for_subject,
    validate_all_policies,
)


@pytest.mark.fast
def test_validate_all_policies_loads_three_files() -> None:
    docs = validate_all_policies()
    names = {d.policy_name for d in docs}
    assert names == {"base", "math", "english"}
    for doc in docs:
        assert doc.policy_version == "1.0"
        assert doc.thresholds


@pytest.mark.fast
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
@pytest.mark.parametrize(
    ("subject", "expected_name"),
    [
        ("math", "math"),
        ("english", "english"),
        ("unknown", "base"),
        ("physics", "base"),
    ],
)
def test_resolve_policy_for_subject(subject: str, expected_name: str) -> None:
    ref = resolve_policy_for_subject(subject)
    assert ref.policy_name == expected_name
    assert ref.policy_version == "1.0"
