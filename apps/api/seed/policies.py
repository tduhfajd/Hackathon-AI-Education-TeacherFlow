"""Seed script — validates policy YAML before the API accepts traffic.

Plan §1.4 entrypoint:
    alembic upgrade head && python -m apps.api.seed.policies && uvicorn ...

Policies live in `apps/api/policies/*.yaml` (versioned in git). This script
does NOT write DB rows — `variant_sets.policy_name` + `policy_version`
record which version ran for each generation.
"""

from __future__ import annotations

import sys

from apps.api.policies import validate_all_policies


def main() -> int:
    try:
        docs = validate_all_policies()
    except Exception as exc:
        print(f"[seed.policies] FATAL: policy validation failed: {exc}", file=sys.stderr)
        return 1

    for doc in docs:
        print(
            f"[seed.policies] OK {doc.policy_name} v{doc.policy_version} "
            f"({len(doc.thresholds)} threshold groups)"
        )
    print(f"[seed.policies] validated {len(docs)} policy file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
