"""Opt-in HTTP smoke against a running stack (local or deployed).

Run:

    API_URL=https://api.teacherflow.ru pytest -m smoke -q

Skipped when `API_URL` is unset so `pytest` / `make test-fast` stay offline.
"""

from __future__ import annotations

import os

import pytest
from urllib.error import URLError
from urllib.request import Request, urlopen

pytestmark = pytest.mark.smoke

_API_URL = os.environ.get("API_URL", "").rstrip("/")
_WEB_URL = os.environ.get("WEB_URL", "").rstrip("/")
_TIMEOUT_S = int(os.environ.get("SMOKE_TIMEOUT_S", "10"))


def _probe(url: str) -> tuple[int, str]:
    req = Request(url, headers={"User-Agent": "teacherflow-pytest-smoke/1"})
    with urlopen(req, timeout=_TIMEOUT_S) as resp:
        return resp.status, resp.read(256).decode("utf-8", errors="replace")


@pytest.fixture(scope="module")
def api_base() -> str:
    if not _API_URL:
        pytest.skip("Set API_URL to run deploy smoke (e.g. https://api.teacherflow.ru)")
    return _API_URL


@pytest.mark.parametrize("path", ["/healthz", "/readyz"])
def test_api_probe(api_base: str, path: str) -> None:
    url = f"{api_base}{path}"
    try:
        status, body = _probe(url)
    except URLError as exc:
        pytest.fail(f"{url} unreachable: {exc.reason}")
    assert status == 200, f"{url} returned {status}: {body!r}"


def test_readyz_database_ok(api_base: str) -> None:
    import json

    url = f"{api_base}/readyz"
    status, body = _probe(url)
    assert status == 200, body
    payload = json.loads(body)
    assert payload["checks"]["database"]["status"] == "ok"


@pytest.mark.skipif(not _WEB_URL, reason="Set WEB_URL to probe the Next.js front (optional)")
def test_web_root_reachable() -> None:
    url = f"{_WEB_URL}/"
    try:
        status, _ = _probe(url)
    except URLError as exc:
        pytest.fail(f"{url} unreachable: {exc.reason}")
    assert status in {200, 307, 308}, f"{url} returned {status}"
