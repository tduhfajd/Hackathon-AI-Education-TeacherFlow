"""Fast tests for GET /subjects/catalog."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from apps.api.main import create_app


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


@pytest.mark.fast
def test_subject_catalog_returns_all_subjects(client: TestClient) -> None:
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
def test_subject_catalog_grade_filter(client: TestClient) -> None:
    resp = client.get("/subjects/catalog", params={"grade": 6})
    assert resp.status_code == 200
    slugs = {s["slug"] for s in resp.json()["subjects"]}
    assert "biology" in slugs
    assert "physics" not in slugs
