"""Integration tests for PDF export and file upload routes.

Day 7. Tests:
  - GET /exports/{id}/pdf → 200 with application/pdf for a completed variant set.
  - 404 for non-existent variant set, 409 for pending set.
  - POST /tasks/upload with mocked image → 201 with parsed text.
"""

from __future__ import annotations

import asyncio
import os
import tempfile
from collections.abc import AsyncIterator
from io import BytesIO
from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from apps.api.db.models import Base
from apps.api.db.session import get_session
from apps.api.main import create_app


@pytest.fixture
async def client(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[AsyncClient]:
    db_fd, db_path = tempfile.mkstemp(suffix=".sqlite")
    os.close(db_fd)
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{db_path}",
        future=True,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def override_get_session():
        async with session_factory() as session:
            yield session

    from apps.api.pipeline import job_runner
    monkeypatch.setattr(job_runner, "_async_session_factory", lambda: session_factory)

    app = create_app()
    app.dependency_overrides[get_session] = override_get_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    pending = list(getattr(app.state, "background_tasks", {}).values())
    if pending:
        done, still_pending = await asyncio.wait(pending, timeout=5)
        for t in still_pending:
            t.cancel()
    await engine.dispose()
    os.unlink(db_path)


@pytest.fixture(autouse=True)
def _force_fake_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_BACKEND", "fake")


async def _signup(client: AsyncClient, email: str) -> str:
    r = await client.post(
        "/auth/signup",
        json={"email": email, "password": "longenough123"},
    )
    assert r.status_code == 201, r.text
    return r.json()["access_token"]


async def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def _create_task_and_variants(client: AsyncClient, headers: dict) -> int:
    """Create a task, generate 3 variants, wait for completion. Returns variant_set_id."""
    task_r = await client.post(
        "/tasks",
        headers=headers,
        json={
            "title": "Дроби export test",
            "subject": "math",
            "original_text": "Найдите 3/4 от числа 60.",
        },
    )
    assert task_r.status_code == 201
    task_id = task_r.json()["id"]

    vs_r = await client.post(
        "/variant_sets",
        headers=headers,
        json={
            "task_id": task_id,
            "n_variants": 3,
            "fixture_id": "m01",
            "expected_answer": "45",
        },
    )
    assert vs_r.status_code == 202
    variant_set_id = vs_r.json()["variant_set_id"]
    job_id = vs_r.json()["job_id"]

    for _ in range(50):
        job_r = await client.get(f"/generation_jobs/{job_id}", headers=headers)
        if job_r.json()["status"] in ("ok", "failed"):
            break
        await asyncio.sleep(0.1)
    assert job_r.json()["status"] == "ok"

    return variant_set_id


async def test_export_docx_happy_path(client: AsyncClient) -> None:
    """GET /exports/{id}/docx returns a valid DOCX for a completed variant set."""
    token = await _signup(client, "docx@example.com")
    headers = await _auth(token)

    vs_id = await _create_task_and_variants(client, headers)

    r = await client.get(f"/exports/{vs_id}/docx", headers=headers)
    assert r.status_code == 200
    assert r.headers["content-type"] == (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    assert "attachment" in r.headers.get("content-disposition", "")
    assert r.content[:2] == b"PK"


async def test_export_pdf_happy_path(client: AsyncClient) -> None:
    """GET /exports/{id}/pdf returns a valid PDF for a completed variant set."""
    token = await _signup(client, "export@example.com")
    headers = await _auth(token)

    vs_id = await _create_task_and_variants(client, headers)

    r = await client.get(f"/exports/{vs_id}/pdf", headers=headers)
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert "attachment" in r.headers.get("content-disposition", "")
    assert r.content[:5] == b"%PDF-"


async def test_export_pdf_not_found(client: AsyncClient) -> None:
    token = await _signup(client, "notfound@example.com")
    headers = await _auth(token)
    r = await client.get("/exports/99999/pdf", headers=headers)
    assert r.status_code == 404


async def test_export_pdf_pending_set_409(client: AsyncClient) -> None:
    """Cannot export a variant set that's still pending."""
    token = await _signup(client, "pending@example.com")
    headers = await _auth(token)

    task_r = await client.post(
        "/tasks",
        headers=headers,
        json={"title": "x", "subject": "math", "original_text": "y"},
    )
    task_id = task_r.json()["id"]

    vs_r = await client.post(
        "/variant_sets",
        headers=headers,
        json={"task_id": task_id, "n_variants": 3, "fixture_id": "m01"},
    )
    assert vs_r.status_code == 202
    vs_id = vs_r.json()["variant_set_id"]

    # Request PDF immediately while still pending/running.
    r = await client.get(f"/exports/{vs_id}/pdf", headers=headers)
    assert r.status_code == 409


async def test_export_pdf_single_variant(client: AsyncClient) -> None:
    token = await _signup(client, "single@example.com")
    headers = await _auth(token)
    vs_id = await _create_task_and_variants(client, headers)

    r = await client.get(
        f"/exports/{vs_id}/pdf",
        headers=headers,
        params={"variant_idx": 0, "include_answers": "false"},
    )
    assert r.status_code == 200, r.text
    assert r.content[:5] == b"%PDF-"


async def test_export_pdf_answers_only(client: AsyncClient) -> None:
    token = await _signup(client, "ansonly@example.com")
    headers = await _auth(token)
    vs_id = await _create_task_and_variants(client, headers)

    r = await client.get(
        f"/exports/{vs_id}/pdf",
        headers=headers,
        params={"answers_only": "true"},
    )
    assert r.status_code == 200, r.text
    assert r.content[:5] == b"%PDF-"


async def test_export_zip_happy_path(client: AsyncClient) -> None:
    token = await _signup(client, "zip@example.com")
    headers = await _auth(token)
    vs_id = await _create_task_and_variants(client, headers)

    r = await client.get(f"/exports/{vs_id}/zip", headers=headers)
    assert r.status_code == 200, r.text
    assert r.headers["content-type"] == "application/zip"
    assert r.content[:2] == b"PK"


async def test_export_zip_with_answers(client: AsyncClient) -> None:
    token = await _signup(client, "zipans@example.com")
    headers = await _auth(token)
    vs_id = await _create_task_and_variants(client, headers)

    r = await client.get(
        f"/exports/{vs_id}/zip",
        headers=headers,
        params={"include_answers": "true"},
    )
    assert r.status_code == 200, r.text
    assert r.content[:2] == b"PK"


async def test_export_cross_user_404(client: AsyncClient) -> None:
    """User B cannot export user A's variant set."""
    t1 = await _signup(client, "expa@example.com")
    t2 = await _signup(client, "expb@example.com")

    vs_id = await _create_task_and_variants(client, await _auth(t1))

    r = await client.get(f"/exports/{vs_id}/pdf", headers=await _auth(t2))
    assert r.status_code == 404


async def test_upload_image_creates_task(client: AsyncClient) -> None:
    """POST /tasks/upload with a mocked image file creates a task."""
    token = await _signup(client, "upload@example.com")
    headers = await _auth(token)

    from PIL import Image

    img = Image.new("RGB", (100, 30), color="white")
    buf = BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    class StubGigaChatClient:
        def __init__(self, **kwargs: object) -> None:
            pass

        def extract_text_from_image(self, **kwargs: object) -> str:
            return "Решите уравнение: x + 5 = 12"

    with patch("apps.api.llm.gigachat_client.GigaChatClient", StubGigaChatClient):
        r = await client.post(
            "/tasks/upload",
            headers=headers,
            data={"title": "OCR задание", "subject": "math"},
            files={"file": ("task.png", buf, "image/png")},
        )

    assert r.status_code == 201, r.text
    body = r.json()
    assert body["source_type"] == "img"
    assert "Решите уравнение" in body["original_text"]


async def test_upload_unsupported_mime_415(client: AsyncClient) -> None:
    token = await _signup(client, "mime@example.com")
    headers = await _auth(token)

    r = await client.post(
        "/tasks/upload",
        headers=headers,
        data={"title": "test", "subject": "math"},
        files={"file": ("file.bin", b"random bytes", "application/octet-stream")},
    )
    assert r.status_code == 415


async def test_upload_txt_file(client: AsyncClient) -> None:
    """POST /tasks/upload with a text file works too."""
    token = await _signup(client, "txt@example.com")
    headers = await _auth(token)

    r = await client.post(
        "/tasks/upload",
        headers=headers,
        data={"title": "Текстовое задание", "subject": "english"},
        files={"file": ("task.txt", b"Translate the following sentence.", "text/plain")},
    )
    assert r.status_code == 201
    assert r.json()["source_type"] == "text"
    assert "Translate" in r.json()["original_text"]
