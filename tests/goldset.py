"""Goldset gate — pipeline must accept ≥80% of variants per goldset entry.

Phase 7: discovers fixtures under all `docs/goldset/<subject>/` dirs, supports
tiers (`smoke` | `coverage` | `strict`) and prints a per-family report.

  GOLDSET_TIER=smoke pytest tests/goldset.py -q
  pytest tests/goldset.py --goldset-tier=coverage

Blocking CI (default): only `blocking_subject_dirs` from docs/goldset/matrix.yaml
(math, english, russian_language). Other subject dirs are report-only when added later.

Backends:
  - `LLM_BACKEND=fake`: replays cassettes; entries without fixtures are SKIPPED
    unless `GOLDSET_STRICT_FAKE=1`.
  - `LLM_BACKEND=gigachat` (CI live): no skip on missing cassette.
"""

from __future__ import annotations

import os

import pytest
import yaml

from apps.api.eval.goldset_matrix import GoldsetEntry, should_block_on_failure
from apps.api.llm.base import LLMError
from apps.api.pipeline.orchestrator import run_pipeline
from tests.goldset_report import get_goldset_report

PASS_RATE_MIN = 0.8
DEFAULT_N_VARIANTS = 3


def _grade_level_from_yaml(level: object) -> int | None:
    if level is None:
        return None
    text = str(level).strip()
    if text.isdigit():
        return int(text)
    if "-" in text:
        tail = text.split("-")[-1].strip()
        if tail.isdigit():
            return int(tail)
    return None


def test_goldset_entry_meets_pass_rate(goldset_entry: GoldsetEntry) -> None:
    """Pipeline produces ≥80% acceptable variants for this entry."""
    yaml_path = goldset_entry.path
    with yaml_path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)

    task_text = data["original_task"]["text"].strip()
    expected_answer = str(data["original_task"]["expected_answer"])
    task_subject = str(data.get("subject", goldset_entry.yaml_subject)).strip().lower()
    grade_level = _grade_level_from_yaml(data.get("level"))

    backend = os.environ.get("LLM_BACKEND", "fake")
    strict_fake = os.environ.get("GOLDSET_STRICT_FAKE") == "1"
    report = get_goldset_report()
    blocking = should_block_on_failure(goldset_entry)

    try:
        result = run_pipeline(
            task_text=task_text,
            expected_answer=expected_answer,
            n_variants=DEFAULT_N_VARIANTS,
            fixture_id=goldset_entry.fixture_id,
            task_subject=task_subject,
            grade_level=grade_level,
        )
    except LLMError as exc:
        if backend == "fake" and not strict_fake:
            report.record(
                goldset_entry,
                "skipped",
                detail=str(exc)[:80],
            )
            pytest.skip(
                f"no fixture set for {goldset_entry.fixture_id}: {exc}"
            )
        report.record(goldset_entry, "failed", detail=str(exc)[:80])
        raise

    ok = result.pass_rate >= PASS_RATE_MIN
    if ok:
        report.record(
            goldset_entry,
            "passed",
            detail=f"pass_rate={result.pass_rate:.0%}",
        )
        return

    detail = (
        f"pass_rate={result.pass_rate:.0%} "
        f"decisions={[(d.variant_idx, d.decision) for d in result.decisions]}"
    )
    if not blocking:
        report.record(goldset_entry, "report_only_fail", detail=detail)
        pytest.skip(f"report-only failure: {yaml_path.stem}: {detail}")

    report.record(goldset_entry, "failed", detail=detail)
    assert result.pass_rate >= PASS_RATE_MIN, (
        f"{yaml_path.stem}: pass_rate={result.pass_rate:.0%} < "
        f"{PASS_RATE_MIN:.0%}. Decisions: "
        f"{[(d.variant_idx, d.decision) for d in result.decisions]}"
    )
