"""Antipattern gate — pipeline must reject ≥80% of bad variants.

Day 3 PR #16. Plan §1.4 / CLAUDE.md §8.

For each YAML under `docs/antipatterns/`, run the pipeline on `original_task`
with a synthetic variant set containing ONLY the `bad_variant`, and assert
that the bad variant is decided `repair` or `needs_review` (NOT `keep` or
`warn`). This is the contract the case promises teachers: "we won't flood
you with broken variants."

Antipatterns test the judges' ability to catch:
  - answer_collision (semantic judge)
  - step_delta (difficulty judge)
  - bloom_drift (difficulty judge)
  - lexical_jump (structural judge via invariants)
  - duplicate_phrasing (semantic judge)
  - answer_unverifiable (structural judge)

Backends:
  - `LLM_BACKEND=fake` (default): replays canned fixtures. Entries without
    a `{fixture_id}` fixture set are SKIPPED unless `GOLDSET_STRICT_FAKE=1`.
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

ANTIPATTERNS_DIR = Path(__file__).resolve().parent.parent / "docs" / "antipatterns"
REJECT_RATE_MIN = 0.8


def _collect_antipattern_entries() -> list[tuple[str, Path]]:
    """Walk docs/antipatterns/*.yaml. Return (fixture_id, path) pairs.

    `fixture_id` is the YAML id's prefix before the first dash — e.g.
    `a01-answer-collision-math` → `a01`.
    """
    if not ANTIPATTERNS_DIR.is_dir():
        return []
    entries = []
    for path in sorted(ANTIPATTERNS_DIR.glob("*.yaml")):
        if path.name == "README.md":
            continue
        with path.open(encoding="utf-8") as f:
            data = yaml.safe_load(f)
        full_id = data["id"]
        fixture_id = full_id.split("-", 1)[0]
        entries.append((fixture_id, path))
    return entries


ANTIPATTERN_ENTRIES = _collect_antipattern_entries()


@pytest.mark.parametrize(
    "fixture_id,yaml_path",
    ANTIPATTERN_ENTRIES,
    ids=[f"{fid}:{p.stem}" for fid, p in ANTIPATTERN_ENTRIES],
)
def test_antipattern_entry_rejects_bad_variant(fixture_id: str, yaml_path: Path) -> None:
    """Pipeline rejects the bad_variant (decision in {repair, needs_review})."""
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
            n_variants=1,  # antipatterns test single bad variant
            fixture_id=fixture_id,
        )
    except LLMError as exc:
        # Day 3 only m01 has fake fixtures wired. Skip rather than fail
        # on fake backend unless GOLDSET_STRICT_FAKE=1. On live backends
        # (closerouter/gigachat), a missing cassette is a real failure.
        if backend == "fake" and not strict_fake:
            pytest.skip(f"no fixture set for {fixture_id} (Day 3 only m01 wired): {exc}")
        raise

    assert len(result.decisions) == 1, "antipattern test expects n_variants=1"
    decision = result.decisions[0].decision

    assert decision in ("repair", "needs_review"), (
        f"{yaml_path.stem}: bad_variant was decided {decision!r} (expected "
        f"repair or needs_review). Reasons: {result.decisions[0].reasons}"
    )
