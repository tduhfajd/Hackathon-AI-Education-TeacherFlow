"""Integration tests for library routes — Day 9."""

from __future__ import annotations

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
async def client() -> AsyncIterator[AsyncClient]:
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

    app = create_app()
    app.dependency_overrides[get_session] = override_get_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    await engine.dispose()
    os.unlink(db_path)


async def _signup(client: AsyncClient, email: str) -> str:
    r = await client.post(
        "/auth/signup",
        json={"email": email, "password": "longenough123"},
    )
    assert r.status_code == 201, r.text
    return r.json()["access_token"]


async def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def test_library_search_by_title(client: AsyncClient) -> None:
    token = await _signup(client, "lib@example.com")
    headers = await _auth(token)

    for title in ("Дроби контрольная", "Уравнения тест", "Геометрия"):
        r = await client.post(
            "/tasks",
            headers=headers,
            json={
                "title": title,
                "subject": "math",
                "original_text": "Текст задания.",
            },
        )
        assert r.status_code == 201

    all_r = await client.get("/library", headers=headers)
    assert len(all_r.json()) == 3

    search_r = await client.get("/library?q=дроби", headers=headers)
    assert search_r.status_code == 200
    titles = [t["title"] for t in search_r.json()]
    assert titles == ["Дроби контрольная"]


async def test_library_pin_orders_pinned_first(client: AsyncClient) -> None:
    token = await _signup(client, "pin@example.com")
    headers = await _auth(token)

    r1 = await client.post(
        "/tasks",
        headers=headers,
        json={"title": "A", "subject": "math", "original_text": "a"},
    )
    r2 = await client.post(
        "/tasks",
        headers=headers,
        json={"title": "B", "subject": "math", "original_text": "b"},
    )
    task_b = r2.json()["id"]

    pin_r = await client.patch(
        f"/library/{task_b}/pin",
        headers=headers,
        json={"pinned": True},
    )
    assert pin_r.status_code == 200
    assert pin_r.json()["pinned"] is True

    list_r = await client.get("/library", headers=headers)
    items = list_r.json()
    assert items[0]["id"] == task_b
    assert items[0]["pinned"] is True


async def test_library_filter_subject_and_tag(client: AsyncClient) -> None:
    token = await _signup(client, "filt@example.com")
    headers = await _auth(token)

    await client.post(
        "/tasks",
        headers=headers,
        json={
            "title": "Дроби",
            "subject": "math",
            "original_text": "a",
            "tags": ["дроби", "5 класс"],
        },
    )
    await client.post(
        "/tasks",
        headers=headers,
        json={
            "title": "Reading",
            "subject": "english",
            "original_text": "b",
            "tags": ["A2"],
        },
    )

    math_r = await client.get("/library?subject=math", headers=headers)
    assert math_r.status_code == 200
    assert len(math_r.json()) == 1
    assert math_r.json()[0]["subject"] == "math"

    tag_r = await client.get("/library?tag=дроби", headers=headers)
    assert tag_r.status_code == 200
    assert len(tag_r.json()) == 1
    assert "дроби" in tag_r.json()[0]["tags"]
