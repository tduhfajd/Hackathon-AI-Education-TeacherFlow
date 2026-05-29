"""Integration tests for the decoupled methodical-check endpoint (T6).

Critical guarantees covered here:
  * REGRESSION — methodical-check never mutates idempotency_key / params and
    never creates a new variant_set (proves decoupling from generation).
  * fail-open — advisor LLMError yields status=error, set untouched.
  * ownership — cross-user set returns 404.
"""

from __future__ import annotations

import os
import tempfile

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from apps.api.db.models import (
    Base,
    MethodicalMaterial,
    Task,
    User,
    Variant,
    VariantSet,
)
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


async def _make_ready_set(
    session_factory,
    user_id: int,
    *,
    subject: str = "math",
    grade: int | None = 6,
    n: int = 3,
    status: str = "ok",
    idempotency_key: str = "idem-key-1",
    params: dict | None = None,
) -> tuple[int, int]:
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
        await s.flush()
        vs = VariantSet(
            task_id=task.id,
            n_variants=n,
            params_json=params or {"n_variants": n, "fixture_id": None},
            policy_name="math_default",
            policy_version="1.0",
            prompt_versions_json={},
            status=status,
            idempotency_key=idempotency_key,
        )
        s.add(vs)
        await s.flush()
        for i in range(n):
            s.add(
                Variant(
                    variant_set_id=vs.id,
                    idx=i,
                    content=f"variant {i}",
                    answer=str(i + 1),
                )
            )
        await s.commit()
        return task.id, vs.id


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
            extracted_text="Тема: пропорции. Сложность: двузначные числа.",
            char_count=44,
        )
        s.add(m)
        await s.commit()
        return m.id


async def test_check_happy_writes_advice(ctx) -> None:
    client, sf = ctx
    headers = await _signup(client, "chk@example.com")
    uid = await _user_id(sf, "chk@example.com")
    _task_id, vs_id = await _make_ready_set(sf, uid)
    mid = await _make_material(sf, uid, scope="general")

    r = await client.post(
        f"/variant_sets/{vs_id}/methodical-check",
        headers=headers,
        json={"material_ids": [mid], "fixture_id": "demo-math"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "ok"
    assert body["overall"] == "minor_issues"
    assert body["material_ids"] == [mid]
    assert body["notes"]

    # Persisted: GET returns the advice after the fact.
    g = await client.get(f"/variant_sets/{vs_id}", headers=headers)
    assert g.status_code == 200
    assert g.json()["methodical_advice"]["status"] == "ok"


async def test_check_auto_selects_matching_materials(ctx) -> None:
    client, sf = ctx
    headers = await _signup(client, "auto@example.com")
    uid = await _user_id(sf, "auto@example.com")
    _task_id, vs_id = await _make_ready_set(sf, uid, subject="math", grade=6)
    gen = await _make_material(sf, uid, scope="general", title="Общие")
    math6 = await _make_material(
        sf, uid, scope="subject", subject="math", grade=6, title="Мат6"
    )
    await _make_material(
        sf, uid, scope="subject", subject="english", grade=6, title="Англ"
    )

    r = await client.post(
        f"/variant_sets/{vs_id}/methodical-check",
        headers=headers,
        json={"auto": True, "fixture_id": "demo-math"},
    )
    assert r.status_code == 200, r.text
    selected = set(r.json()["material_ids"])
    assert gen in selected
    assert math6 in selected
    # English material must NOT be auto-selected for a math task.
    assert len(selected) == 2


async def test_check_no_materials_is_aligned(ctx) -> None:
    client, sf = ctx
    headers = await _signup(client, "none@example.com")
    uid = await _user_id(sf, "none@example.com")
    _task_id, vs_id = await _make_ready_set(sf, uid)

    r = await client.post(
        f"/variant_sets/{vs_id}/methodical-check",
        headers=headers,
        json={"auto": True},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "ok"
    assert body["material_ids"] == []
    assert body["overall"] == "aligned"
    assert body["notes"] == []


async def test_check_pending_set_409(ctx) -> None:
    client, sf = ctx
    headers = await _signup(client, "pend@example.com")
    uid = await _user_id(sf, "pend@example.com")
    _task_id, vs_id = await _make_ready_set(sf, uid, status="pending")
    mid = await _make_material(sf, uid)

    r = await client.post(
        f"/variant_sets/{vs_id}/methodical-check",
        headers=headers,
        json={"material_ids": [mid], "fixture_id": "demo-math"},
    )
    assert r.status_code == 409


async def test_check_fail_open_on_advisor_error(
    ctx, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, sf = ctx
    headers = await _signup(client, "failopen@example.com")
    uid = await _user_id(sf, "failopen@example.com")
    _task_id, vs_id = await _make_ready_set(sf, uid)
    mid = await _make_material(sf, uid)

    def _boom(**_kwargs):
        raise LLMError("advisor down")

    monkeypatch.setattr(
        "apps.api.pipeline.methodical_advisor.methodical_advice", _boom
    )

    r = await client.post(
        f"/variant_sets/{vs_id}/methodical-check",
        headers=headers,
        json={"material_ids": [mid], "fixture_id": "demo-math"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "error"
    assert body["notes"] == []

    # Set and its variants are untouched by the failed check.
    g = await client.get(f"/variant_sets/{vs_id}", headers=headers)
    assert g.status_code == 200
    assert len(g.json()["variants"]) == 3


async def test_check_ownership_cross_user_404(ctx) -> None:
    client, sf = ctx
    owner = await _signup(client, "co_owner@example.com")
    intruder = await _signup(client, "co_intruder@example.com")
    _ = owner
    uid = await _user_id(sf, "co_owner@example.com")
    _task_id, vs_id = await _make_ready_set(sf, uid)
    mid = await _make_material(sf, uid)

    r = await client.post(
        f"/variant_sets/{vs_id}/methodical-check",
        headers=intruder,
        json={"material_ids": [mid], "fixture_id": "demo-math"},
    )
    assert r.status_code == 404


async def test_check_does_not_change_idempotency_or_create_set(ctx) -> None:
    """REGRESSION: decoupling — check must not touch the generation contract."""
    client, sf = ctx
    headers = await _signup(client, "regress@example.com")
    uid = await _user_id(sf, "regress@example.com")
    task_id, vs_id = await _make_ready_set(
        sf, uid, idempotency_key="frozen-key", params={"n_variants": 3, "k": "v"}
    )
    mid = await _make_material(sf, uid)

    r = await client.post(
        f"/variant_sets/{vs_id}/methodical-check",
        headers=headers,
        json={"material_ids": [mid], "fixture_id": "demo-math"},
    )
    assert r.status_code == 200, r.text

    async with sf() as s:
        vs = await s.get(VariantSet, vs_id)
        assert vs.idempotency_key == "frozen-key"
        assert vs.params_json == {"n_variants": 3, "k": "v"}
        assert vs.methodical_advice_json is not None  # only this column changed
        count = (
            await s.execute(
                select(func.count())
                .select_from(VariantSet)
                .where(VariantSet.task_id == task_id)
            )
        ).scalar_one()
        assert count == 1


async def test_check_too_many_materials_422(ctx) -> None:
    client, sf = ctx
    headers = await _signup(client, "many@example.com")
    uid = await _user_id(sf, "many@example.com")
    _task_id, vs_id = await _make_ready_set(sf, uid)

    r = await client.post(
        f"/variant_sets/{vs_id}/methodical-check",
        headers=headers,
        json={"material_ids": [1, 2, 3, 4, 5, 6], "fixture_id": "demo-math"},
    )
    assert r.status_code == 422
