"""Integration tests for share links — Day 8."""

from __future__ import annotations

import asyncio
import os
import tempfile
from collections.abc import AsyncIterator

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
    task_r = await client.post(
        "/tasks",
        headers=headers,
        json={
            "title": "Share test",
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


async def test_create_and_read_public_share(client: AsyncClient) -> None:
    token = await _signup(client, "share@example.com")
    headers = await _auth(token)
    vs_id = await _create_task_and_variants(client, headers)

    create_r = await client.post(
        "/share_links",
        headers=headers,
        json={"variant_set_id": vs_id},
    )
    assert create_r.status_code == 201, create_r.text
    slug = create_r.json()["slug"]
    assert slug
    assert f"/share/{slug}" in create_r.json()["url"]

    public_r = await client.get(f"/share/{slug}")
    assert public_r.status_code == 200
    body = public_r.json()
    assert body["title"] == "Share test"
    assert len(body["variants"]) == 3
    assert body["view_count"] == 1

    public_r2 = await client.get(f"/share/{slug}")
    assert public_r2.json()["view_count"] == 2


async def test_public_share_unknown_slug_404(client: AsyncClient) -> None:
    r = await client.get("/share/nonexistent-slug-xyz")
    assert r.status_code == 404


async def test_share_pending_variant_set_409(client: AsyncClient) -> None:
    token = await _signup(client, "sharepending@example.com")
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
    vs_id = vs_r.json()["variant_set_id"]

    r = await client.post(
        "/share_links",
        headers=headers,
        json={"variant_set_id": vs_id},
    )
    assert r.status_code == 409
