#!/usr/bin/env python3
"""Regenerate `apps/api/prompts/fixtures/` and `tests/cassettes/` from gold-set.

Day 0 stub. Day 1+ implementation will:
  1. Load every YAML under `docs/goldset/`.
  2. For each entry, call the live GigaChat backend for each prompt
     (analyzer, structural_judge, difficulty_judge, semantic_judge, repair).
  3. Write responses to `apps/api/prompts/fixtures/{prompt}/{fixture_id}.json`
     and `tests/cassettes/{prompt}__{fixture_id}.json` (recorded mode).
  4. Diff against previous run; print human-readable summary.

Until then, this script's job is to fail loudly so nobody assumes Day-1
work is done.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    from apps.api.eval.goldset_matrix import collect_goldset_entries

    entries = collect_goldset_entries()
    by_dir: dict[str, int] = {}
    for e in entries:
        by_dir[e.subject_dir] = by_dir.get(e.subject_dir, 0) + 1
    print(
        "regen_goldset.py: Day 0 stub — cassette regeneration not implemented yet.",
        file=sys.stderr,
    )
    print(
        f"Discovered {len(entries)} goldset YAML(s) in {len(by_dir)} subject dir(s): "
        + ", ".join(f"{k}={v}" for k, v in sorted(by_dir.items())),
        file=sys.stderr,
    )
    print("Run when prompts or policies change (after implementation lands).", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
