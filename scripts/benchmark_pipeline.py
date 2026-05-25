#!/usr/bin/env python3
"""Benchmark pipeline wall-clock and LLM call counts on goldset entries.

Usage:
  LLM_BACKEND=fake python scripts/benchmark_pipeline.py
  set -a && source .env && set +a && python scripts/benchmark_pipeline.py --quality-mode full

Prints a TSV table: fixture, subject, path, seconds, llm_calls, skipped, pass_rate,
repair_attempts, decisions.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def _entries(fixture_filter: str | None, tier: str) -> list[tuple[str, Path, str]]:
    if "apps" not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    from apps.api.eval.goldset_matrix import (
        collect_goldset_entries,
        filter_entries_by_tier,
        resolve_tier,
    )

    entries = filter_entries_by_tier(
        collect_goldset_entries(), resolve_tier(tier)
    )
    out: list[tuple[str, Path, str]] = []
    for entry in entries:
        if fixture_filter and entry.fixture_id != fixture_filter:
            continue
        out.append((entry.fixture_id, entry.path, entry.subject_dir))
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--fixture", help="Run only this fixture prefix (e.g. m01)")
    parser.add_argument("-n", "--n-variants", type=int, default=3)
    parser.add_argument(
        "--quality-mode",
        choices=("fast", "full"),
        default="full",
    )
    parser.add_argument(
        "--modes",
        nargs="+",
        choices=("fast", "full"),
        help="Run multiple quality modes (overrides --quality-mode)",
    )
    parser.add_argument(
        "--markdown",
        action="store_true",
        help="Print a markdown table (for slides)",
    )
    parser.add_argument(
        "--goldset-tier",
        choices=("smoke", "coverage", "strict", "all"),
        default=None,
        help="Which goldset entries to run (default: GOLDSET_TIER or coverage)",
    )
    args = parser.parse_args()
    quality_modes = args.modes if args.modes else [args.quality_mode]

    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))

    from apps.api.llm.base import LLMError
    from apps.api.pipeline.orchestrator import run_pipeline

    backend = os.environ.get("LLM_BACKEND", "fake")
    rows: list[str] = []
    header = (
        "fixture\tsubject\tmode\tpath\tsec\tllm_calls\tskipped\tpass_rate\t"
        "repairs\tdecisions\tbackend"
    )
    rows.append(header)

    for quality_mode in quality_modes:
        tier = args.goldset_tier or os.environ.get("GOLDSET_TIER", "coverage")
        for fixture_id, yaml_path, subject in _entries(args.fixture, tier):
            import yaml

            data = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
            task_text = data["original_task"]["text"].strip()
            expected_answer = str(data["original_task"]["expected_answer"])
            try:
                t0 = time.monotonic()
                result = run_pipeline(
                    task_text=task_text,
                    expected_answer=expected_answer,
                    n_variants=args.n_variants,
                    fixture_id=fixture_id,
                    quality_mode=quality_mode,  # type: ignore[arg-type]
                )
                elapsed = time.monotonic() - t0
            except LLMError as exc:
                rows.append(
                    f"{fixture_id}\t{subject}\t{quality_mode}\tERR\t0\t0\t0\t"
                    f"0\t0\t{exc!r}\t{backend}"
                )
                continue

            decisions = ",".join(d.decision for d in result.decisions)
            rows.append(
                f"{fixture_id}\t{subject}\t{quality_mode}\t{result.generation_path}\t"
                f"{elapsed:.2f}\t{result.llm_calls_total}\t{result.llm_calls_skipped}\t"
                f"{result.pass_rate:.2f}\t{result.repair_attempts}\t{decisions}\t{backend}"
            )

    if args.markdown:
        cols = header.split("\t")
        print("| " + " | ".join(cols) + " |")
        print("| " + " | ".join("---" for _ in cols) + " |")
        for line in rows[1:]:
            print("| " + " | ".join(line.split("\t")) + " |")
    else:
        print("\n".join(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
