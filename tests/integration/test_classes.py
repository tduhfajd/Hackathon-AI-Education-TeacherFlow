"""Integration tests for classes API (Stage B)."""

from __future__ import annotations

import io
import os
import tempfile
from collections.abc import AsyncIterator

import pytest
from docx import Document
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from apps.api import ratelimit
from apps.api.config import get_settings
from apps.api.db.models import Base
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


async def test_classes_crud_and_members(client: AsyncClient) -> None:
    token = await _signup(client, "classes@example.com")
    headers = await _auth(token)

    create = await client.post("/classes", json={"name": "5А"}, headers=headers)
    assert create.status_code == 201
    class_id = create.json()["id"]

    listing = await client.get("/classes", headers=headers)
    assert listing.status_code == 200
    assert len(listing.json()) == 1
    assert listing.json()[0]["member_count"] == 0

    bootstrap = await client.post(
        f"/classes/{class_id}/members/import",
        json={"text": "Иванов И.\nПетров П.\nСидоров С.", "apply": True},
        headers=headers,
    )
    assert bootstrap.status_code == 200
    assert len(bootstrap.json()["members"]) == 3

    preview = await client.post(
        f"/classes/{class_id}/members/import",
        json={"text": "Дистант 1\nДистант 2", "apply": False},
        headers=headers,
    )
    assert preview.status_code == 200
    assert preview.json()["count"] == 2
    assert preview.json()["applied"] is False

    applied = await client.post(
        f"/classes/{class_id}/members/import",
        json={"text": "Дистант 1\nДистант 2", "apply": True},
        headers=headers,
    )
    assert applied.status_code == 200
    assert applied.json()["applied"] is True
    assert len(applied.json()["members"]) == 5

    replace = await client.put(
        f"/classes/{class_id}/members",
        json={"members": [{"display_name": "Один"}, {"display_name": "Два"}]},
        headers=headers,
    )
    assert replace.status_code == 200
    assert [m["display_name"] for m in replace.json()] == ["Один", "Два"]

    patch = await client.patch(
        f"/classes/{class_id}",
        json={"name": "5Б"},
        headers=headers,
    )
    assert patch.status_code == 200
    assert patch.json()["name"] == "5Б"

    delete = await client.delete(f"/classes/{class_id}", headers=headers)
    assert delete.status_code == 204

    missing = await client.get(f"/classes/{class_id}/members", headers=headers)
    assert missing.status_code == 404


async def test_classes_cross_user_404(client: AsyncClient) -> None:
    t1 = await _signup(client, "owner@example.com")
    t2 = await _signup(client, "other@example.com")
    created = await client.post(
        "/classes",
        json={"name": "Секрет"},
        headers=await _auth(t1),
    )
    class_id = created.json()["id"]
    r = await client.get(
        f"/classes/{class_id}/members",
        headers=await _auth(t2),
    )
    assert r.status_code == 404


async def test_classes_import_docx_preview_and_apply(client: AsyncClient) -> None:
    token = await _signup(client, "classes-docx@example.com")
    headers = await _auth(token)
    created = await client.post("/classes", json={"name": "6А"}, headers=headers)
    class_id = created.json()["id"]

    buf = io.BytesIO()
    doc = Document()
    doc.add_paragraph("Мария К.")
    doc.add_paragraph("Пётр Л.")
    doc.save(buf)
    content = buf.getvalue()

    preview = await client.post(
        f"/classes/{class_id}/members/import-docx?apply=false",
        headers=headers,
        files={
            "file": (
                "roster.docx",
                content,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert preview.status_code == 200, preview.text
    assert preview.json()["applied"] is False
    assert preview.json()["count"] == 2

    apply = await client.post(
        f"/classes/{class_id}/members/import-docx?apply=true",
        headers=headers,
        files={
            "file": (
                "roster.docx",
                content,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert apply.status_code == 200, apply.text
    assert apply.json()["applied"] is True
    assert len(apply.json()["members"]) == 2
