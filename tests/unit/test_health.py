"""Unit tests for /healthz and /readyz.

Run via TestClient (no network, no port binding) — included in
`pytest -m fast`. Real HTTP smoke against a running stack lives in
`scripts/smoke.py` and is invoked via `make smoke`.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from apps.api.config import get_settings
from apps.api.db.session import _async_session_factory, get_async_engine, get_sync_engine
from apps.api.main import app
from apps.api.middleware import REQUEST_ID_HEADER


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """In-memory SQLite so /readyz database probe does not need Postgres."""
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    monkeypatch.setenv("ALEMBIC_DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    get_settings.cache_clear()
    get_async_engine.cache_clear()
    get_sync_engine.cache_clear()
    _async_session_factory.cache_clear()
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
def test_readyz_returns_ok_with_database_check(client: TestClient) -> None:
    resp = client.get("/readyz")
    assert resp.status_code == 200
    body = resp.json()
    assert body["ok"] is True
    assert set(body["checks"].keys()) == {"database", "redis", "gigachat"}
    assert body["checks"]["database"]["status"] == "ok"
    assert body["checks"]["redis"]["status"] == "skipped"
    assert body["checks"]["gigachat"]["status"] == "skipped"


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
