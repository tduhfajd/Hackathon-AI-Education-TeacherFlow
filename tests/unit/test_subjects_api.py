"""Fast tests for GET /subjects/catalog."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from apps.api.config import get_settings
from apps.api.main import create_app


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


@pytest.fixture(autouse=True)
def _clear_settings_cache() -> None:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.mark.fast
def test_subject_catalog_returns_all_subjects_when_rollout_on(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SUBJECTS_ALL_ENABLED", "1")
    get_settings.cache_clear()
    resp = client.get("/subjects/catalog")
    assert resp.status_code == 200
    data = resp.json()
    assert data["catalog_version"] == "2026.1"
    slugs = {s["slug"] for s in data["subjects"]}
    assert "math" in slugs
    assert "dnkr" in slugs
    assert "obzr" in slugs
    assert "orkse" in slugs
    assert "individual_project" in slugs


@pytest.mark.fast
def test_subject_catalog_grade_filter(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SUBJECTS_ALL_ENABLED", "1")
    get_settings.cache_clear()
    resp = client.get("/subjects/catalog", params={"grade": 6})
    assert resp.status_code == 200
    slugs = {s["slug"] for s in resp.json()["subjects"]}
    assert "biology" in slugs
    assert "physics" not in slugs


@pytest.mark.fast
def test_subject_catalog_demo_only_when_rollout_off(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SUBJECTS_ALL_ENABLED", "0")
    get_settings.cache_clear()
    resp = client.get("/subjects/catalog")
    assert resp.status_code == 200
    slugs = {s["slug"] for s in resp.json()["subjects"]}
    assert slugs <= {"math", "english"}
    assert "physics" not in slugs
