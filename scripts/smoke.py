#!/usr/bin/env python3
"""Smoke test against a running API instance.

Base probes hit `/healthz` and `/readyz`.
Optional `--e2e` additionally validates the MVP path:
signup -> create task -> generate variants -> export PDF.

Designed for two contexts:

  1. Local: after `make dev` is up, `make smoke` should print OK and exit 0.
  2. Day 10: deployed-stack check — points at https://api.teacherflow.ru
     via API_URL env var.

Day 1 PR #3 wires the actual `/healthz` + `/readyz` routes. Until then this
script's job is to give a clean "API not reachable" message instead of a
stack trace, so contributors know the stack isn't up rather than chasing a
phantom bug.

Exit codes:
    0 — all requested probes passed
    1 — one or both endpoints returned non-200 or did not respond
    2 — bad CLI args
"""

from __future__ import annotations

import argparse
import json
import os
import random
import string
import sys
import time
from urllib.parse import urlencode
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


def _request_json(
    method: str,
    url: str,
    *,
    timeout: int,
    token: str | None = None,
    payload: dict | None = None,
) -> tuple[int, dict]:
    body = None
    headers = {"User-Agent": "teacherflow-smoke/0.1", "Accept": "application/json"}
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = Request(url, data=body, method=method, headers=headers)
    with urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        return resp.status, (json.loads(raw) if raw else {})


def _rand_suffix(n: int = 8) -> str:
    alphabet = string.ascii_lowercase + string.digits
    return "".join(random.choice(alphabet) for _ in range(n))


def _run_e2e(api_base: str, timeout: int) -> tuple[bool, str]:
    started = time.perf_counter()
    email = f"smoke_{_rand_suffix()}@example.com"
    password = "smoke-pass-123"

    try:
        _, signup = _request_json(
            "POST",
            f"{api_base}/auth/signup",
            timeout=timeout,
            payload={"email": email, "password": password},
        )
        token = signup["access_token"]

        _, task = _request_json(
            "POST",
            f"{api_base}/tasks",
            timeout=timeout,
            token=token,
            payload={
                "title": "Smoke E2E task",
                "subject": "math",
                "grade_level": 6,
                "source_type": "text",
                "original_text": "Найдите 3/4 от числа 60.",
                "tags": ["smoke"],
            },
        )
        task_id = int(task["id"])

        _, create = _request_json(
            "POST",
            f"{api_base}/variant_sets",
            timeout=timeout,
            token=token,
            payload={
                "task_id": task_id,
                "n_variants": 2,
                "fixture_id": "m01",
                "expected_answer": "",
                "quality_mode": "fast",
                "variation_types": ["numbers"],
            },
        )
        job_id = int(create["job_id"])
        variant_set_id = int(create["variant_set_id"])

        deadline = time.time() + 45
        terminal_status: str | None = None
        while time.time() < deadline:
            _, job = _request_json(
                "GET",
                f"{api_base}/generation_jobs/{job_id}",
                timeout=timeout,
                token=token,
            )
            status = str(job.get("status"))
            if status in {"ok", "partial", "failed", "cancelled"}:
                terminal_status = status
                break
            time.sleep(1.0)

        if terminal_status not in {"ok", "partial"}:
            return False, f"generation terminal status={terminal_status!r}"

        query = urlencode(
            {
                "layout": "handout",
                "include_answers": "false",
                "show_variant_number": "true",
            }
        )
        req = Request(
            f"{api_base}/exports/{variant_set_id}/pdf?{query}",
            method="GET",
            headers={
                "User-Agent": "teacherflow-smoke/0.1",
                "Authorization": f"Bearer {token}",
            },
        )
        with urlopen(req, timeout=timeout) as resp:
            content_type = resp.headers.get("Content-Type", "")
            data = resp.read(5)
            if resp.status != 200:
                return False, f"export status={resp.status}"
            if "application/pdf" not in content_type:
                return False, f"export content-type={content_type!r}"
            if data != b"%PDF-":
                return False, "export body is not a PDF"

        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return True, f"e2e OK in {elapsed_ms}ms"
    except Exception as exc:  # noqa: BLE001
        return False, f"e2e failed: {exc!r}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--api-url", default=DEFAULT_API_URL,
                        help=f"Base API URL (default: {DEFAULT_API_URL})")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_S,
                        help=f"Per-request timeout, seconds (default: {DEFAULT_TIMEOUT_S})")
    parser.add_argument("--web-url", default=DEFAULT_WEB_URL,
                        help="Optional Next.js base URL (e.g. https://teacherflow.ru)")
    parser.add_argument(
        "--e2e",
        action="store_true",
        help="Run authenticated MVP flow: signup -> create task -> generate -> export PDF",
    )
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

    if failed == 0 and args.e2e:
        ok, detail = _run_e2e(base, args.timeout)
        verdict = "OK  " if ok else "FAIL"
        print(f"{verdict} {base}  e2e  {detail}")
        if not ok:
            failed += 1

    if failed:
        print(f"\nsmoke: {failed}/{len(targets)} probes failed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
