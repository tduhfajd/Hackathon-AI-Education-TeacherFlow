"""Goldset gate — pipeline must accept ≥80% of variants per goldset entry.

Day 3 PR #16. Plan §1.4 / CLAUDE.md §8.

For each YAML under `docs/goldset/{math,english}/`, run the full pipeline
on `original_task` and assert `pass_rate ≥ 0.8` (variants decided `keep`
or `warn`). This is the contract the case promises teachers: "give us
a reference, we give you 8+/10 usable variants on first try."

Backends:
  - `LLM_BACKEND=fake` (default for local dev): replays canned fixtures.
    Entries without a `{fixture_id}` fixture set are SKIPPED, not failed —
    Day 3 only has m01 wired. Set `GOLDSET_STRICT_FAKE=1` to fail instead.
  - `LLM_BACKEND=gigachat` (CI): live calls. No skip — every entry must pass.

This module is NOT marked @pytest.mark.fast — it runs N pipelines, each
making multiple LLM round-trips when live.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
import yaml

from apps.api.llm.base import LLMError
from apps.api.pipeline.orchestrator import run_pipeline

GOLDSET_DIR = Path(__file__).resolve().parent.parent / "docs" / "goldset"
PASS_RATE_MIN = 0.8
DEFAULT_N_VARIANTS = 3


def _collect_goldset_entries() -> list[tuple[str, Path]]:
    """Walk docs/goldset/{math,english}/*.yaml. Return (fixture_id, path) pairs.

    `fixture_id` is the YAML id's prefix before the first dash — e.g.
    `m01-fractions-mult` → `m01`. That matches the cassette/fixture key
    convention used in apps/api/prompts/fixtures/.
    """
    if not GOLDSET_DIR.is_dir():
        return []
    entries = []
    for subdir in ("math", "english"):
        for path in sorted((GOLDSET_DIR / subdir).glob("*.yaml")):
            with path.open(encoding="utf-8") as f:
                data = yaml.safe_load(f)
            full_id = data["id"]
            fixture_id = full_id.split("-", 1)[0]
            entries.append((fixture_id, path))
    return entries


GOLDSET_ENTRIES = _collect_goldset_entries()


@pytest.mark.parametrize(
    "fixture_id,yaml_path",
    GOLDSET_ENTRIES,
    ids=[f"{fid}:{p.stem}" for fid, p in GOLDSET_ENTRIES],
)
def test_goldset_entry_meets_pass_rate(fixture_id: str, yaml_path: Path) -> None:
    """Pipeline produces ≥80% acceptable variants for this entry."""
    with yaml_path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)

    task_text = data["original_task"]["text"].strip()
    expected_answer = str(data["original_task"]["expected_answer"])

    backend = os.environ.get("LLM_BACKEND", "fake")
    strict_fake = os.environ.get("GOLDSET_STRICT_FAKE") == "1"

    try:
        result = run_pipeline(
            task_text=task_text,
            expected_answer=expected_answer,
            n_variants=DEFAULT_N_VARIANTS,
            fixture_id=fixture_id,
        )
    except LLMError as exc:
        # Day 3 only m01 has fake fixtures wired. Skip rather than fail
        # on fake backend unless GOLDSET_STRICT_FAKE=1. On live backends
        # (closerouter/gigachat), a missing cassette is a real failure.
        if backend == "fake" and not strict_fake:
            pytest.skip(f"no fixture set for {fixture_id} (Day 3 only m01 wired): {exc}")
        raise

    assert result.pass_rate >= PASS_RATE_MIN, (
        f"{yaml_path.stem}: pass_rate={result.pass_rate:.0%} < "
        f"{PASS_RATE_MIN:.0%}. Decisions: "
        f"{[(d.variant_idx, d.decision) for d in result.decisions]}"
    )
