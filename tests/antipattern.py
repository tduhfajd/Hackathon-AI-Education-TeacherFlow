"""Antipattern gate — pipeline must reject ≥80% of bad variants.

Day 3 PR #16, rewired Day 6.

For each YAML under `docs/antipatterns/`, we run the analyzer on
`original_task`, then construct a synthetic variant set whose first
member is the YAML `bad_variant` and whose second is the original task
(treated as a variant of itself). We run all three judges + voting on
that set and assert that variant idx=0 (the deliberately bad one) is
decided `repair` or `needs_review` — NOT `keep` or `warn`.

Why a 2-variant set rather than 1: `GeneratorOutput` enforces
`minItems=2` so the schema can't be hydrated with a lone variant, and
the semantic judge intrinsically reasons about a set (collisions,
duplicates). Pairing bad-vs-reference is what the case actually
promises to catch — "this variant collides with / duplicates / strays
from the original" — so it's also the right thing to test.

Backends:
  - `LLM_BACKEND=fake` (default): SKIPPED — antipatterns aren't wired into
    fake fixtures and won't be (they're a live-only quality gate). Set
    `GOLDSET_STRICT_FAKE=1` to turn skips into failures.
  - `LLM_BACKEND=closerouter` / `gigachat`: live calls. Every entry must
    pass for the gate to be green.

This module is NOT marked @pytest.mark.fast — it runs N pipelines, each
making multiple LLM round-trips when live.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
import yaml

from apps.api.llm.base import LLMError
from apps.api.pipeline.analyzer import analyze
from apps.api.pipeline.judges import (
    difficulty_judge,
    semantic_judge,
    structural_judge,
)
from apps.api.pipeline.schemas import (
    GeneratedVariant,
    GeneratorOutput,
)
from apps.api.pipeline.voting import vote_on_variant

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
    """Judges + voting reject the bad_variant (decision in {repair, needs_review})."""
    with yaml_path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)

    task_text = data["original_task"]["text"].strip()
    expected_answer = str(data["original_task"]["expected_answer"])
    bad_text = data["bad_variant"]["text"].strip()
    bad_answer = str(data["bad_variant"]["expected_answer"])

    backend = os.environ.get("LLM_BACKEND", "fake")
    strict_fake = os.environ.get("GOLDSET_STRICT_FAKE") == "1"

    try:
        profile = analyze(task_text=task_text, fixture_id=fixture_id)

        # Build a 2-variant set so the schema validates and the semantic
        # judge has a peer to compare against. idx=0 is the YAML bad_variant
        # (what we judge); idx=1 is the original treated as a variant.
        variants = GeneratorOutput(
            variants=[
                GeneratedVariant(idx=0, text=bad_text, answer=bad_answer),
                GeneratedVariant(idx=1, text=task_text, answer=expected_answer),
            ]
        )

        structural_results = [
            structural_judge(
                analyzer_output=profile,
                variant_text=v.text,
                fixture_id=fixture_id,
                variant_idx=v.idx,
            )
            for v in variants.variants
        ]
        difficulty_results = [
            difficulty_judge(
                reference_text=task_text,
                variant_text=v.text,
                reference_profile=profile,
                fixture_id=fixture_id,
                variant_idx=v.idx,
            )
            for v in variants.variants
        ]
        semantic_result = semantic_judge(
            reference_text=task_text,
            variants=variants,
            fixture_id=fixture_id,
        )
    except LLMError as exc:
        # Antipatterns are a live-only gate. On fake backend (no fixtures
        # wired by design), skip unless GOLDSET_STRICT_FAKE=1.
        if backend == "fake" and not strict_fake:
            pytest.skip(f"antipattern gate is live-only ({backend}): {exc}")
        raise

    decision = vote_on_variant(
        variant_idx=0,
        structural=structural_results[0],
        difficulty=difficulty_results[0],
        semantic=semantic_result,
    )

    assert decision.decision in ("repair", "needs_review"), (
        f"{yaml_path.stem}: bad_variant was decided {decision.decision!r} "
        f"(expected repair or needs_review). pass_count={decision.pass_count}. "
        f"Reasons: {decision.reasons}"
    )
