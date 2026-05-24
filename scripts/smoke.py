#!/usr/bin/env python3
"""Smoke test against a running API instance.

Hits `/healthz` and `/readyz`. For classes v1 (assign + share + PDF) use
`make smoke-classes` or see docs/smoke-classes-v1.md.

Designed for two contexts:

  1. Local: after `make dev` is up, `make smoke` should print OK and exit 0.
  2. Day 10: deployed-stack check — points at https://api.teacherflow.ru
     via API_URL env var.

Day 1 PR #3 wires the actual `/healthz` + `/readyz` routes. Until then this
script's job is to give a clean "API not reachable" message instead of a
stack trace, so contributors know the stack isn't up rather than chasing a
phantom bug.

Exit codes:
    0 — both endpoints returned 200
    1 — one or both endpoints returned non-200 or did not respond
    2 — bad CLI args
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from urllib.error import URLError
from urllib.request import Request, urlopen

DEFAULT_TIMEOUT_S = 5
DEFAULT_API_URL = os.environ.get("API_URL", "http://localhost:8000")
DEFAULT_WEB_URL = os.environ.get("WEB_URL", "")


def _probe(url: str, timeout: int) -> tuple[bool, str]:
    """Return (ok, detail)."""
    req = Request(url, headers={"User-Agent": "teacherflow-smoke/0.1"})
    try:
        with urlopen(req, timeout=timeout) as resp:
            status = resp.status
            body = resp.read(256).decode("utf-8", errors="replace")
            return status == 200, f"{status} {body!r}"
    except URLError as exc:
        return False, f"unreachable: {exc.reason}"
    except Exception as exc:  # noqa: BLE001 — surface anything as a clean message
        return False, f"error: {exc!r}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--api-url", default=DEFAULT_API_URL,
                        help=f"Base API URL (default: {DEFAULT_API_URL})")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_S,
                        help=f"Per-request timeout, seconds (default: {DEFAULT_TIMEOUT_S})")
    parser.add_argument("--web-url", default=DEFAULT_WEB_URL,
                        help="Optional Next.js base URL (e.g. https://teacherflow.ru)")
    args = parser.parse_args()

    base = args.api_url.rstrip("/")
    targets = [f"{base}/healthz", f"{base}/readyz"]
    if args.web_url:
        targets.append(args.web_url.rstrip("/") + "/")

    failed = 0
    for url in targets:
        t0 = time.perf_counter()
        ok, detail = _probe(url, args.timeout)
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        verdict = "OK  " if ok else "FAIL"
        print(f"{verdict} {url}  {elapsed_ms}ms  {detail}")
        if not ok:
            failed += 1

    if failed:
        print(f"\nsmoke: {failed}/{len(targets)} probes failed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
