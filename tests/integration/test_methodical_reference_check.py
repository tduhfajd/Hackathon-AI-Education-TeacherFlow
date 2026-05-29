"""Integration tests for the reference (эталон) methodical-check endpoint.

Reference-first contour: POST /tasks/{id}/methodical-check checks the эталон
itself against materials, before generation. Independent from the variant-set
check. Covers happy path + persistence, auto-selection, no-materials alignment,
fail-open, ownership, and the 5-material cap.
"""

from __future__ import annotations

import os
import tempfile

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from apps.api.db.models import Base, MethodicalMaterial, Task, User
from apps.api.db.session import get_session
from apps.api.llm.base import LLMError
from apps.api.main import create_app


@pytest.fixture
async def ctx():
    db_fd, db_path = tempfile.mkstemp(suffix=".sqlite")
    os.close(db_fd)
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", future=True)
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
        yield ac, session_factory

    await engine.dispose()
    os.unlink(db_path)


async def _signup(client: AsyncClient, email: str) -> dict[str, str]:
    r = await client.post(
        "/auth/signup", json={"email": email, "password": "longenough123"}
    )
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


async def _user_id(session_factory, email: str) -> int:
    async with session_factory() as s:
        u = (await s.execute(select(User).where(User.email == email))).scalar_one()
        return u.id


async def _make_task(
    session_factory,
    user_id: int,
    *,
    subject: str = "math",
    grade: int | None = 6,
) -> int:
    async with session_factory() as s:
        task = Task(
            user_id=user_id,
            title="t",
            subject=subject,
            grade_level=grade,
            source_type="text",
            original_text="Решите пропорцию: 3/4 = x/8.",
        )
        s.add(task)
        await s.commit()
        return task.id


async def _make_material(
    session_factory,
    user_id: int,
    *,
    scope: str = "general",
    subject: str | None = None,
    grade: int | None = None,
    title: str = "Материал",
) -> int:
    async with session_factory() as s:
        m = MethodicalMaterial(
            user_id=user_id,
            title=title,
            material_type="methodichka",
            scope=scope,
            subject=subject,
            grade_level=grade,
            source_type="txt",
            extracted_text="Тема: пропорции. Критерии: записать ход решения.",
            char_count=48,
        )
        s.add(m)
        await s.commit()
        return m.id


async def test_reference_check_happy_writes_advice(ctx) -> None:
    client, sf = ctx
    headers = await _signup(client, "rchk@example.com")
    uid = await _user_id(sf, "rchk@example.com")
    task_id = await _make_task(sf, uid)
    mid = await _make_material(sf, uid, scope="general")

    r = await client.post(
        f"/tasks/{task_id}/methodical-check",
        headers=headers,
        json={"material_ids": [mid], "fixture_id": "demo-math"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "ok"
    assert body["overall"] == "minor_issues"
    assert body["material_ids"] == [mid]
    assert body["notes"]
    # Reference check: no variants exist, so every note targets the эталон.
    assert all(note["variant_indexes"] == [] for note in body["notes"])

    # Persisted on the task: GET returns the advice afterwards.
    g = await client.get(f"/tasks/{task_id}", headers=headers)
    assert g.status_code == 200
    assert g.json()["methodical_advice"]["status"] == "ok"


async def test_reference_check_auto_selects_matching(ctx) -> None:
    client, sf = ctx
    headers = await _signup(client, "rauto@example.com")
    uid = await _user_id(sf, "rauto@example.com")
    task_id = await _make_task(sf, uid, subject="math", grade=6)
    gen = await _make_material(sf, uid, scope="general", title="Общие")
    math6 = await _make_material(
        sf, uid, scope="subject", subject="math", grade=6, title="Мат6"
    )
    await _make_material(
        sf, uid, scope="subject", subject="english", grade=6, title="Англ"
    )

    r = await client.post(
        f"/tasks/{task_id}/methodical-check",
        headers=headers,
        json={"auto": True, "fixture_id": "demo-math"},
    )
    assert r.status_code == 200, r.text
    selected = set(r.json()["material_ids"])
    assert gen in selected
    assert math6 in selected
    assert len(selected) == 2


async def test_reference_check_no_materials_is_aligned(ctx) -> None:
    client, sf = ctx
    headers = await _signup(client, "rnone@example.com")
    uid = await _user_id(sf, "rnone@example.com")
    task_id = await _make_task(sf, uid)

    r = await client.post(
        f"/tasks/{task_id}/methodical-check",
        headers=headers,
        json={"auto": True},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "ok"
    assert body["material_ids"] == []
    assert body["overall"] == "aligned"
    assert body["notes"] == []


async def test_reference_check_fail_open(ctx, monkeypatch: pytest.MonkeyPatch) -> None:
    client, sf = ctx
    headers = await _signup(client, "rfail@example.com")
    uid = await _user_id(sf, "rfail@example.com")
    task_id = await _make_task(sf, uid)
    mid = await _make_material(sf, uid)

    def _boom(**_kwargs):
        raise LLMError("advisor down")

    monkeypatch.setattr(
        "apps.api.pipeline.methodical_advisor.methodical_reference_advice", _boom
    )

    r = await client.post(
        f"/tasks/{task_id}/methodical-check",
        headers=headers,
        json={"material_ids": [mid], "fixture_id": "demo-math"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "error"
    assert body["notes"] == []


async def test_reference_check_ownership_cross_user_404(ctx) -> None:
    client, sf = ctx
    _owner = await _signup(client, "rco_owner@example.com")
    intruder = await _signup(client, "rco_intruder@example.com")
    uid = await _user_id(sf, "rco_owner@example.com")
    task_id = await _make_task(sf, uid)
    mid = await _make_material(sf, uid)

    r = await client.post(
        f"/tasks/{task_id}/methodical-check",
        headers=intruder,
        json={"material_ids": [mid], "fixture_id": "demo-math"},
    )
    assert r.status_code == 404


async def test_reference_check_too_many_materials_422(ctx) -> None:
    client, sf = ctx
    headers = await _signup(client, "rmany@example.com")
    uid = await _user_id(sf, "rmany@example.com")
    task_id = await _make_task(sf, uid)

    r = await client.post(
        f"/tasks/{task_id}/methodical-check",
        headers=headers,
        json={"material_ids": [1, 2, 3, 4, 5, 6], "fixture_id": "demo-math"},
    )
    assert r.status_code == 422
