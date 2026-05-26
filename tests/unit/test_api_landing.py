"""API root landing page."""

import pytest
from fastapi.testclient import TestClient

from apps.api.main import create_app


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


@pytest.mark.fast
def test_api_root_returns_html_landing(client: TestClient) -> None:
    resp = client.get("/")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
    assert "TeacherFlow API" in resp.text
    assert "/docs" in resp.text
    assert "/healthz" in resp.text
    assert "Контроль сложности" in resp.text
    assert "goldset" in resp.text
    assert "Цепочка генерации" in resp.text
    assert "/zakazchik/pipeline" in resp.text
