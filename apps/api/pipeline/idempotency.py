"""Idempotency-key derivation for POST /variant_sets.

A teacher's UI polls `/generation_jobs/{id}` every 2 sec; if the same POST
fires twice (network blip, double-click, retry), we must NOT spawn a second
pipeline. The key is `sha256(task_id | canonical_params_json | user_id)`
and the DB enforces `UNIQUE(idempotency_key)` on variant_sets.

Canonical JSON (sorted keys, compact separators) so equivalent dicts hash
identically regardless of how the client serialized them. `ensure_ascii=False`
keeps Russian content stable across JSON encoders.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any


def canonical_params_json(params: dict[str, Any]) -> str:
    """Stable, key-order-independent JSON serialization for hashing."""
    return json.dumps(params, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_idempotency_key(
    *, task_id: int, params: dict[str, Any], user_id: int
) -> str:
    """sha256 hex digest of (task_id | canonical_params | user_id).

    Per CLAUDE.md §6: scope is (user_id, task_id, params). Two teachers
    requesting the same params on a shared task get different keys (they
    each get their own variant_set).
    """
    payload = f"{task_id}|{canonical_params_json(params)}|{user_id}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
