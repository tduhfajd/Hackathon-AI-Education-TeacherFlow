"""Unit tests for /healthz and /readyz.

Run via TestClient (no network, no port binding) — included in
`pytest -m fast`. Real HTTP smoke against a running stack lives in
`scripts/smoke.py` and is invoked via `make smoke`.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from apps.api.main import app
from apps.api.middleware import REQUEST_ID_HEADER


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.mark.fast
def test_healthz_returns_ok(client: TestClient) -> None:
    resp = client.get("/healthz")
    assert resp.status_code == 200
    body = resp.json()
    assert body["ok"] is True
    assert body["service"] == "teacherflow-api"
    assert "timestamp" in body


@pytest.mark.fast
def test_readyz_returns_ok_with_skipped_checks(client: TestClient) -> None:
    """Day 1 baseline: dependencies are 'skipped', overall ok=True."""
    resp = client.get("/readyz")
    assert resp.status_code == 200
    body = resp.json()
    assert body["ok"] is True
    assert set(body["checks"].keys()) == {"database", "redis", "gigachat"}
    assert all(check["status"] == "skipped" for check in body["checks"].values())


@pytest.mark.fast
def test_request_id_echoed_when_provided(client: TestClient) -> None:
    resp = client.get("/healthz", headers={REQUEST_ID_HEADER: "test-id-123"})
    assert resp.headers[REQUEST_ID_HEADER] == "test-id-123"


@pytest.mark.fast
def test_request_id_generated_when_missing(client: TestClient) -> None:
    resp = client.get("/healthz")
    rid = resp.headers.get(REQUEST_ID_HEADER)
    assert rid is not None
    assert len(rid) >= 16  # uuid4 hex is 32 chars; tolerate shorter just in case
