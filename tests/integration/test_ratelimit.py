"""Integration tests for in-process rate limits — Day 9."""

from __future__ import annotations

import asyncio
import os
import tempfile
from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from apps.api import ratelimit
from apps.api.config import get_settings
from apps.api.db.models import Base
from apps.api.db.session import get_session
from apps.api.main import create_app


@pytest.fixture
async def client(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[AsyncClient]:
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    get_settings.cache_clear()
    ratelimit.reset()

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
    ratelimit.reset()
    get_settings.cache_clear()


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
            "title": "Rate test",
            "subject": "math",
            "original_text": "Найдите 3/4 от числа 60.",
        },
    )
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
    assert vs_r.status_code == 202, vs_r.text
    variant_set_id = vs_r.json()["variant_set_id"]
    job_id = vs_r.json()["job_id"]

    for _ in range(50):
        job_r = await client.get(f"/generation_jobs/{job_id}", headers=headers)
        if job_r.json()["status"] in ("ok", "failed"):
            break
        await asyncio.sleep(0.1)

    return variant_set_id


async def test_api_rate_limit_returns_429(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("RATE_LIMIT_API_PER_MINUTE", "3")
    get_settings.cache_clear()
    ratelimit.reset()

    token = await _signup(client, "api429@example.com")
    headers = await _auth(token)
    ratelimit.reset()

    for _ in range(3):
        r = await client.get("/tasks", headers=headers)
        assert r.status_code == 200

    r = await client.get("/tasks", headers=headers)
    assert r.status_code == 429


async def test_generate_rate_limit_returns_429(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("RATE_LIMIT_GENERATE_PER_HOUR", "1")
    get_settings.cache_clear()
    ratelimit.reset()

    token = await _signup(client, "gen429@example.com")
    headers = await _auth(token)

    await _create_task_and_variants(client, headers)

    task_r = await client.post(
        "/tasks",
        headers=headers,
        json={"title": "Second", "subject": "math", "original_text": "x"},
    )
    task_id = task_r.json()["id"]

    vs_r = await client.post(
        "/variant_sets",
        headers=headers,
        json={"task_id": task_id, "n_variants": 3, "fixture_id": "m01"},
    )
    assert vs_r.status_code == 429
