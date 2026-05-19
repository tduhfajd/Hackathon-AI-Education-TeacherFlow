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


def main() -> int:
    print(
        "regen_goldset.py: Day 0 stub. Implementation lands Day 1 alongside "
        "real prompts and Pydantic schemas under apps/api/. "
        "Run when prompts or policies change.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
