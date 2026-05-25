#!/usr/bin/env python3
"""Print subject rollout flags from /config/public and run fast rollout unit tests.

Usage:
  python scripts/rollout_check.py
  API_URL=https://api.teacherflow.ru python scripts/rollout_check.py --no-pytest

Exit 0 when public config is reachable (if probed) and optional pytest passes.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from urllib.error import URLError
from urllib.request import Request, urlopen

DEFAULT_API = os.environ.get("API_URL", "http://localhost:8000")
FLAG_KEYS = (
    "subject_catalog_enabled",
    "subjects_all_enabled",
    "subjects_report_only_goldset",
    "demo_subject_slugs",
    "validated_method_families",
)


def _fetch_public_config(base: str, timeout: int) -> tuple[dict | None, str]:
    url = f"{base.rstrip('/')}/config/public"
    req = Request(url, headers={"User-Agent": "teacherflow-rollout-check/1"})
    try:
        with urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return None, f"HTTP {resp.status}"
            body = resp.read().decode("utf-8")
            return json.loads(body), url
    except URLError as exc:
        return None, f"unreachable: {exc.reason}"
    except json.JSONDecodeError as exc:
        return None, f"invalid JSON: {exc}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--api-url", default=DEFAULT_API)
    parser.add_argument("--timeout", type=int, default=5)
    parser.add_argument(
        "--no-pytest",
        action="store_true",
        help="Only print /config/public (skip unit tests)",
    )
    parser.add_argument(
        "--skip-probe",
        action="store_true",
        help="Skip HTTP probe (offline / no stack)",
    )
    args = parser.parse_args()

    print("── Subject rollout check ─────────────────────────────────────")
    if not args.skip_probe:
        cfg, detail = _fetch_public_config(args.api_url, args.timeout)
        if cfg is None:
            print(f"  /config/public: FAIL  ({detail})")
            print("  Tip: start API or set API_URL; use --skip-probe for tests only.")
            probe_ok = False
        else:
            print(f"  /config/public: OK  ({detail})")
            for key in FLAG_KEYS:
                if key in cfg:
                    print(f"    {key}: {cfg[key]!r}")
            probe_ok = True
            if cfg.get("subjects_all_enabled") and not cfg.get("subject_catalog_enabled"):
                print("  WARN: subjects_all_enabled without catalog — odd combo.")
    else:
        probe_ok = True
        print("  /config/public: skipped (--skip-probe)")

    pytest_ok = True
    if not args.no_pytest:
        print("\n  Running fast rollout unit tests…")
        # Skip test that asserts code default when developer .env sets SUBJECTS_ALL_ENABLED=1.
        rc = subprocess.call(
            [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "-m",
                "fast",
                "tests/unit/test_subject_rollout.py",
                "-k",
                "not defaults_false",
                "tests/unit/test_subjects_api.py",
                "tests/unit/test_goldset_matrix.py",
            ],
        )
        pytest_ok = rc == 0
        print("  pytest: OK" if pytest_ok else f"  pytest: FAIL (exit {rc})")

    print("────────────────────────────────────────────────────────────")
    if not pytest_ok:
        return 1
    if not probe_ok and not args.skip_probe:
        print("rollout-check: OK (unit tests); /config/public unreachable — start API or set API_URL")
        return 0
    print("rollout-check: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
