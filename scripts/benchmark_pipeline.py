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

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
GOLDSET_DIR = REPO_ROOT / "docs" / "goldset"


def _entries(fixture_filter: str | None) -> list[tuple[str, Path, str]]:
    out: list[tuple[str, Path, str]] = []
    for subdir in ("math", "english"):
        for path in sorted((GOLDSET_DIR / subdir).glob("*.yaml")):
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            fixture_id = data["id"].split("-", 1)[0]
            if fixture_filter and fixture_id != fixture_filter:
                continue
            out.append((fixture_id, path, subdir))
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
    args = parser.parse_args()
    quality_modes = args.modes if args.modes else [args.quality_mode]

    if "apps" not in sys.path:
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
        for fixture_id, yaml_path, subject in _entries(args.fixture):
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
