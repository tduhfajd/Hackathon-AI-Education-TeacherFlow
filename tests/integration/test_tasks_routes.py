"""Integration tests for tasks routes — POST/GET/list, auth, cross-user 404.

Day 4 PR #17. aiosqlite in-memory, full table set so subsequent PRs that
reuse this harness (variants flow) only need to extend, not rewrite.

Pattern mirrors test_auth_routes.py: per-test engine + dependency override
for get_session. We create ALL tables (not just `tasks`) so the model's
SQLite-shim columns get exercised end-to-end — that's the point of PR #17.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from apps.api.db.models import Base
from apps.api.db.session import get_session
from apps.api.main import create_app


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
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


async def _signup(client: AsyncClient, email: str) -> str:
    r = await client.post(
        "/auth/signup",
        json={"email": email, "password": "longenough123"},
    )
    assert r.status_code == 201, r.text
    return r.json()["access_token"]


async def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


# --- create ---------------------------------------------------------------

async def test_create_task_returns_201_with_body(client: AsyncClient) -> None:
    token = await _signup(client, "t1@example.com")
    r = await client.post(
        "/tasks",
        headers=await _auth(token),
        json={
            "title": "Дроби",
            "subject": "math",
            "original_text": "Найдите 3/8 от числа 56.",
            "tags": ["дроби", "5-класс"],
        },
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["title"] == "Дроби"
    assert body["subject"] == "math"
    assert body["source_type"] == "text"  # default
    assert body["tags"] == ["дроби", "5-класс"]
    assert body["pinned"] is False
    assert isinstance(body["id"], int)


async def test_create_task_without_token_401(client: AsyncClient) -> None:
    r = await client.post(
        "/tasks",
        json={"title": "x", "subject": "math", "original_text": "y"},
    )
    assert r.status_code == 401


async def test_create_task_unknown_subject_422(client: AsyncClient) -> None:
    token = await _signup(client, "t2@example.com")
    r = await client.post(
        "/tasks",
        headers=await _auth(token),
        json={"title": "x", "subject": "quantum_poetry", "original_text": "y"},
    )
    assert r.status_code == 422


async def test_create_task_history_grade_9_ok(client: AsyncClient) -> None:
    token = await _signup(client, "hist@example.com")
    r = await client.post(
        "/tasks",
        headers=await _auth(token),
        json={
            "title": "История",
            "subject": "history",
            "grade_level": 9,
            "original_text": "Опишите причины событий 1914 года.",
        },
    )
    assert r.status_code == 201, r.text
    assert r.json()["subject"] == "history"
    assert r.json()["grade_level"] == 9


async def test_create_task_physics_wrong_grade_422(client: AsyncClient) -> None:
    token = await _signup(client, "phys@example.com")
    r = await client.post(
        "/tasks",
        headers=await _auth(token),
        json={
            "title": "Физика",
            "subject": "physics",
            "grade_level": 5,
            "original_text": "y",
        },
    )
    assert r.status_code == 422


async def test_create_task_empty_title_422(client: AsyncClient) -> None:
    token = await _signup(client, "t3@example.com")
    r = await client.post(
        "/tasks",
        headers=await _auth(token),
        json={"title": "", "subject": "math", "original_text": "y"},
    )
    assert r.status_code == 422


# --- list -----------------------------------------------------------------

async def test_list_tasks_returns_own_only_newest_first(client: AsyncClient) -> None:
    t1 = await _signup(client, "a@example.com")
    t2 = await _signup(client, "b@example.com")
    # a creates two, b creates one — a should see only their own, newest first.
    await client.post("/tasks", headers=await _auth(t1),
                      json={"title": "first", "subject": "math", "original_text": "x"})
    await client.post("/tasks", headers=await _auth(t1),
                      json={"title": "second", "subject": "english", "original_text": "y"})
    await client.post("/tasks", headers=await _auth(t2),
                      json={"title": "other-user", "subject": "math", "original_text": "z"})

    r = await client.get("/tasks", headers=await _auth(t1))
    assert r.status_code == 200
    titles = [t["title"] for t in r.json()]
    assert titles == ["second", "first"]


async def test_list_tasks_without_token_401(client: AsyncClient) -> None:
    r = await client.get("/tasks")
    assert r.status_code == 401


# --- get ------------------------------------------------------------------

async def test_get_task_owner_returns_200(client: AsyncClient) -> None:
    token = await _signup(client, "owner@example.com")
    cr = await client.post(
        "/tasks", headers=await _auth(token),
        json={"title": "mine", "subject": "math", "original_text": "x"},
    )
    task_id = cr.json()["id"]

    r = await client.get(f"/tasks/{task_id}", headers=await _auth(token))
    assert r.status_code == 200
    assert r.json()["title"] == "mine"


async def test_get_task_cross_user_returns_404_not_403(client: AsyncClient) -> None:
    """Cross-user MUST be 404, not 403 — never leak existence to other users."""
    t1 = await _signup(client, "owner@example.com")
    t2 = await _signup(client, "stranger@example.com")
    cr = await client.post(
        "/tasks", headers=await _auth(t1),
        json={"title": "private", "subject": "math", "original_text": "x"},
    )
    task_id = cr.json()["id"]

    r = await client.get(f"/tasks/{task_id}", headers=await _auth(t2))
    assert r.status_code == 404


async def test_get_task_missing_returns_404(client: AsyncClient) -> None:
    token = await _signup(client, "x@example.com")
    r = await client.get("/tasks/999999", headers=await _auth(token))
    assert r.status_code == 404


# --- patch ----------------------------------------------------------------

async def test_patch_task_title(client: AsyncClient) -> None:
    token = await _signup(client, "patch@example.com")
    cr = await client.post(
        "/tasks",
        headers=await _auth(token),
        json={"title": "old", "subject": "math", "original_text": "x"},
    )
    task_id = cr.json()["id"]

    r = await client.patch(
        f"/tasks/{task_id}",
        headers=await _auth(token),
        json={"title": "new title"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["title"] == "new title"
    assert r.json()["original_text"] == "x"


async def test_patch_task_text_clears_analyzed_cache(client: AsyncClient) -> None:
    """Plan P1-A: editing reference text invalidates tasks.analyzed_json."""
    from sqlalchemy import select

    from apps.api.db.models import Task
    from apps.api.db.session import _async_session_factory

    token = await _signup(client, "cache@example.com")
    cr = await client.post(
        "/tasks",
        headers=await _auth(token),
        json={"title": "t", "subject": "math", "original_text": "old"},
    )
    task_id = cr.json()["id"]

    factory = _async_session_factory()
    async with factory() as session:
        task = (await session.execute(select(Task).where(Task.id == task_id))).scalar_one()
        task.analyzed_json = {"subject": "math", "steps": 2}
        await session.commit()

    r = await client.patch(
        f"/tasks/{task_id}",
        headers=await _auth(token),
        json={"original_text": "new text"},
    )
    assert r.status_code == 200, r.text

    async with factory() as session:
        task = (await session.execute(select(Task).where(Task.id == task_id))).scalar_one()
        assert task.analyzed_json is None


async def test_patch_task_original_text_html(client: AsyncClient) -> None:
    token = await _signup(client, "html@example.com")
    cr = await client.post(
        "/tasks",
        headers=await _auth(token),
        json={"title": "t", "subject": "math", "original_text": "plain"},
    )
    task_id = cr.json()["id"]

    r = await client.patch(
        f"/tasks/{task_id}",
        headers=await _auth(token),
        json={
            "original_text_html": "<p><strong>Задача</strong> 1)</p><script>x</script>",
        },
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["original_text_html"] is not None
    assert "<script" not in body["original_text_html"]
    assert "Задача" in body["original_text"]
    assert "1)" in body["original_text"]


async def test_patch_task_records_modification_event_and_rollback(
    client: AsyncClient,
) -> None:
    token = await _signup(client, "hist@example.com")
    cr = await client.post(
        "/tasks",
        headers=await _auth(token),
        json={"title": "t", "subject": "math", "original_text": "version one"},
    )
    task_id = cr.json()["id"]

    r = await client.patch(
        f"/tasks/{task_id}",
        headers=await _auth(token),
        json={"original_text": "version two"},
    )
    assert r.status_code == 200, r.text

    ev = await client.get(
        f"/tasks/{task_id}/modification_events",
        headers=await _auth(token),
    )
    assert ev.status_code == 200, ev.text
    edited = [e for e in ev.json() if e["event_type"] == "task_edited"]
    assert len(edited) >= 1
    snap_id = next(
        e["id"]
        for e in edited
        if e["detail"].get("before", {}).get("original_text") == "version one"
    )

    rb = await client.post(
        f"/tasks/{task_id}/rollback",
        headers=await _auth(token),
        json={"event_id": snap_id},
    )
    assert rb.status_code == 200, rb.text
    assert rb.json()["original_text"] == "version one"


async def test_patch_task_empty_body_422(client: AsyncClient) -> None:
    token = await _signup(client, "patch2@example.com")
    cr = await client.post(
        "/tasks",
        headers=await _auth(token),
        json={"title": "t", "subject": "math", "original_text": "x"},
    )
    task_id = cr.json()["id"]

    r = await client.patch(
        f"/tasks/{task_id}",
        headers=await _auth(token),
        json={},
    )
    assert r.status_code == 422


async def test_patch_task_cross_user_404(client: AsyncClient) -> None:
    t1 = await _signup(client, "powner@example.com")
    t2 = await _signup(client, "pstranger@example.com")
    cr = await client.post(
        "/tasks",
        headers=await _auth(t1),
        json={"title": "private", "subject": "math", "original_text": "x"},
    )
    task_id = cr.json()["id"]

    r = await client.patch(
        f"/tasks/{task_id}",
        headers=await _auth(t2),
        json={"title": "hijack"},
    )
    assert r.status_code == 404


# --- delete ---------------------------------------------------------------

async def test_delete_task_returns_204(client: AsyncClient) -> None:
    token = await _signup(client, "del@example.com")
    cr = await client.post(
        "/tasks",
        headers=await _auth(token),
        json={"title": "gone", "subject": "math", "original_text": "x"},
    )
    task_id = cr.json()["id"]

    r = await client.delete(f"/tasks/{task_id}", headers=await _auth(token))
    assert r.status_code == 204

    r2 = await client.get(f"/tasks/{task_id}", headers=await _auth(token))
    assert r2.status_code == 404


async def test_analyze_task_returns_profile_and_caches(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LLM_BACKEND", "fake")
    token = await _signup(client, "analyze@example.com")
    cr = await client.post(
        "/tasks",
        headers=await _auth(token),
        json={
            "title": "Дроби",
            "subject": "math",
            "original_text": "Найдите 3/8 от числа 56.",
        },
    )
    task_id = cr.json()["id"]

    r = await client.post(
        f"/tasks/{task_id}/analyze",
        headers=await _auth(token),
        json={"fixture_id": "m01"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["cache_hit"] is False
    profile = body["analyzed_profile"]
    assert profile["subject"] == "math"
    assert profile["invariants"]
    assert body["analyzed_profile"]["steps"] >= 1

    r2 = await client.get(f"/tasks/{task_id}", headers=await _auth(token))
    assert r2.status_code == 200
    assert r2.json()["analyzed_profile"] is not None
    assert r2.json()["analyzed_profile"]["subject"] == "math"

    r3 = await client.post(
        f"/tasks/{task_id}/analyze",
        headers=await _auth(token),
        json={"fixture_id": "m01"},
    )
    assert r3.status_code == 200
    assert r3.json()["cache_hit"] is True


async def test_delete_task_cross_user_404(client: AsyncClient) -> None:
    t1 = await _signup(client, "downer@example.com")
    t2 = await _signup(client, "dstranger@example.com")
    cr = await client.post(
        "/tasks",
        headers=await _auth(t1),
        json={"title": "private", "subject": "math", "original_text": "x"},
    )
    task_id = cr.json()["id"]

    r = await client.delete(f"/tasks/{task_id}", headers=await _auth(t2))
    assert r.status_code == 404

    r2 = await client.get(f"/tasks/{task_id}", headers=await _auth(t1))
    assert r2.status_code == 200


async def test_create_task_biology_grade_6_when_rollout_on(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from apps.api.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("SUBJECT_CATALOG_ENABLED", "1")
    monkeypatch.setenv("SUBJECTS_ALL_ENABLED", "1")
    get_settings.cache_clear()

    token = await _signup(client, "bio6@example.com")
    r = await client.post(
        "/tasks",
        headers=await _auth(token),
        json={
            "title": "Грибы",
            "subject": "biology",
            "grade_level": 6,
            "original_text": "К какому царству относятся шампиньоны?",
        },
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["subject"] == "biology"
    assert body["grade_level"] == 6


async def test_create_task_rejects_non_demo_subject_when_rollout_off(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from apps.api.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("SUBJECT_CATALOG_ENABLED", "1")
    monkeypatch.setenv("SUBJECTS_ALL_ENABLED", "0")
    get_settings.cache_clear()

    token = await _signup(client, "rollout-gate@example.com")
    r = await client.post(
        "/tasks",
        headers=await _auth(token),
        json={
            "title": "Физика",
            "subject": "physics",
            "grade_level": 8,
            "original_text": "Опишите закон Ома.",
        },
    )
    assert r.status_code == 422, r.text
    assert r.json()["detail"] == "Выберите предмет из списка"
