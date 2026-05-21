"""Unit tests for idempotency-key derivation.

Day 4 PR #18. Verifies canonical JSON stability and that the key changes
when any of (task_id, params, user_id) changes.
"""

from __future__ import annotations

import pytest

from apps.api.pipeline.idempotency import canonical_params_json, compute_idempotency_key


@pytest.mark.fast
def test_canonical_json_sorts_keys() -> None:
    a = canonical_params_json({"z": 1, "a": 2})
    b = canonical_params_json({"a": 2, "z": 1})
    assert a == b
    assert a == '{"a":2,"z":1}'


@pytest.mark.fast
def test_canonical_json_preserves_unicode() -> None:
    result = canonical_params_json({"text": "Найдите 3/8"})
    assert "Найдите" in result  # not escaped to \u


@pytest.mark.fast
def test_key_stable_under_reordering() -> None:
    k1 = compute_idempotency_key(
        task_id=1, params={"n_variants": 3, "fixture_id": "m01"}, user_id=10
    )
    k2 = compute_idempotency_key(
        task_id=1, params={"fixture_id": "m01", "n_variants": 3}, user_id=10
    )
    assert k1 == k2


@pytest.mark.fast
def test_key_differs_by_user_id() -> None:
    k1 = compute_idempotency_key(task_id=1, params={}, user_id=10)
    k2 = compute_idempotency_key(task_id=1, params={}, user_id=20)
    assert k1 != k2


@pytest.mark.fast
def test_key_differs_by_task_id() -> None:
    k1 = compute_idempotency_key(task_id=1, params={}, user_id=10)
    k2 = compute_idempotency_key(task_id=2, params={}, user_id=10)
    assert k1 != k2


@pytest.mark.fast
def test_key_differs_by_n_variants() -> None:
    k1 = compute_idempotency_key(task_id=1, params={"n_variants": 3}, user_id=10)
    k2 = compute_idempotency_key(task_id=1, params={"n_variants": 5}, user_id=10)
    assert k1 != k2


@pytest.mark.fast
def test_key_differs_by_fixture_id() -> None:
    k1 = compute_idempotency_key(task_id=1, params={"fixture_id": "m01"}, user_id=10)
    k2 = compute_idempotency_key(task_id=1, params={"fixture_id": "m02"}, user_id=10)
    assert k1 != k2


@pytest.mark.fast
def test_key_differs_by_variation_types() -> None:
    k1 = compute_idempotency_key(
        task_id=1,
        params={"variation_types": ["numbers", "context"]},
        user_id=10,
    )
    k2 = compute_idempotency_key(
        task_id=1,
        params={"variation_types": ["numbers"]},
        user_id=10,
    )
    assert k1 != k2


@pytest.mark.fast
def test_key_is_hex_sha256() -> None:
    key = compute_idempotency_key(task_id=1, params={}, user_id=10)
    assert len(key) == 64
    assert all(c in "0123456789abcdef" for c in key)
