"""Integration tests for variant set assignments (Stage C)."""

from __future__ import annotations

import os
import tempfile
from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from apps.api import ratelimit
from apps.api.config import get_settings
from apps.api.db.models import Base, ClassMember, SchoolClass, Task, Variant, VariantSet
from apps.api.db.session import get_session
from apps.api.main import create_app


@pytest.fixture
async def client(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[AsyncClient]:
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "false")
    get_settings.cache_clear()
    ratelimit.reset()

    db_fd, db_path = tempfile.mkstemp(suffix=".sqlite")
    os.close(db_fd)
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{db_path}",
        connect_args={"timeout": 30},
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
        ac.session_factory = session_factory  # type: ignore[attr-defined]
        yield ac

    await engine.dispose()
    os.unlink(db_path)


async def _signup(client: AsyncClient, email: str) -> tuple[str, int]:
    r = await client.post(
        "/auth/signup",
        json={"email": email, "password": "longenough123"},
    )
    assert r.status_code == 201, r.text
    body = r.json()
    return body["access_token"], body["user"]["id"]


async def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def _seed_ready_variant_set(
    session_factory: async_sessionmaker,
    user_id: int,
    *,
    n_variants: int = 5,
) -> tuple[int, list[int], int]:
    async with session_factory() as session:
        task = Task(
            user_id=user_id,
            title="Assign test",
            subject="math",
            source_type="text",
            original_text="2+2",
        )
        session.add(task)
        await session.flush()
        vs = VariantSet(
            task_id=task.id,
            n_variants=n_variants,
            params_json={},
            policy_name="math",
            policy_version="1",
            prompt_versions_json={},
            status="ok",
        )
        session.add(vs)
        await session.flush()
        variant_ids: list[int] = []
        for i in range(n_variants):
            v = Variant(
                variant_set_id=vs.id,
                idx=i,
                content=f"Q{i}",
                answer=str(i),
                judge_results_json={"draft": False, "structural": {"pass": True}},
            )
            session.add(v)
            await session.flush()
            variant_ids.append(v.id)
        school_class = SchoolClass(user_id=user_id, name="5А")
        session.add(school_class)
        await session.flush()
        for i in range(20):
            session.add(
                ClassMember(
                    class_id=school_class.id,
                    display_name=f"Ученик {i + 1}",
                    sort_order=i,
                )
            )
        await session.commit()
        return vs.id, variant_ids, school_class.id


async def test_assign_and_latest(client: AsyncClient) -> None:
    token, user_id = await _signup(client, "assign@example.com")
    headers = await _auth(token)

    vs_id, _variant_ids, class_id = await _seed_ready_variant_set(
        client.session_factory, user_id  # type: ignore[attr-defined]
    )

    members = await client.get(f"/classes/{class_id}/members", headers=headers)
    member_ids = [m["id"] for m in members.json()]

    body = {
        "class_id": class_id,
        "members": [
            {"member_id": mid, "on_site": i < 17, "remote": i >= 17}
            for i, mid in enumerate(member_ids)
        ],
    }
    created = await client.post(
        f"/variant_sets/{vs_id}/assignments",
        json=body,
        headers=headers,
    )
    assert created.status_code == 201, created.text
    data = created.json()
    assert len(data["rows"]) == 20
    assert data["warnings"]["variants_repeat"] is True
    on_site = [r for r in data["rows"] if r["on_site"]]
    assert len(on_site) == 17

    latest = await client.get(
        f"/variant_sets/{vs_id}/assignments/latest",
        headers=headers,
    )
    assert latest.status_code == 200
    assert latest.json()["id"] == data["id"]

    shuffle = await client.post(
        f"/variant_sets/{vs_id}/assignments/{data['id']}/shuffle",
        json={},
        headers=headers,
    )
    assert shuffle.status_code == 200
    assert shuffle.json()["id"] != data["id"]

    remote_row = next(r for r in data["rows"] if r["remote"])
    share_r = await client.post(
        f"/assignment_rows/{remote_row['id']}/share_links",
        headers=headers,
    )
    assert share_r.status_code == 201, share_r.text
    slug = share_r.json()["slug"]

    public = await client.get(f"/share/{slug}")
    assert public.status_code == 200
    body = public.json()
    assert body["kind"] == "variant_card"
    assert body["student_label"] == remote_row["display_name"]
    assert "answer" not in body

    on_site_row = next(r for r in data["rows"] if r["on_site"] and not r["remote"])
    deny = await client.post(
        f"/assignment_rows/{on_site_row['id']}/share_links",
        headers=headers,
    )
    assert deny.status_code == 422

    handouts = await client.post(
        f"/variant_sets/{vs_id}/assignments/{data['id']}/export?mode=handouts",
        headers=headers,
    )
    assert handouts.status_code == 200, handouts.text
    assert handouts.headers["content-type"] == "application/pdf"
    assert len(handouts.content) > 500

    answer_key = await client.post(
        f"/variant_sets/{vs_id}/assignments/{data['id']}/export?mode=answer_key",
        headers=headers,
    )
    assert answer_key.status_code == 200, answer_key.text
    assert answer_key.headers["content-type"] == "application/pdf"
