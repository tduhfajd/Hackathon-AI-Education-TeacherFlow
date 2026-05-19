"""Seed script — populates idempotent reference data on container start.

Plan §1.4 entrypoint:
    alembic upgrade head && python -m apps.api.seed.policies && uvicorn ...

Day 1 baseline: nothing to seed yet. Policies (`apps/api/policies/*.yaml`)
land on Day 3 — at that point this script will:

  1. Walk `apps/api/policies/*.yaml` and validate frontmatter
     (policy_name, policy_version, axes, thresholds).
  2. Crash loudly if any policy is malformed — container won't start.

It deliberately does NOT write rows to the database: policy data lives
in YAML (versioned in git), and `variant_sets.policy_name +
policy_version` records *which* version ran. No DB table for policies.

For Day 1 this prints a stub message and exits 0 so the entrypoint chain
in PR #6 doesn't break.
"""

from __future__ import annotations

import sys


def main() -> int:
    print(
        "[seed.policies] Day 1 baseline: no policies to validate yet. "
        "apps/api/policies/*.yaml lands on Day 3 — this script will then "
        "validate frontmatter and refuse to start the container on malformed YAML."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
