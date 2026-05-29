"""Integration tests for methodical-materials CRUD routes (T4)."""

from __future__ import annotations

import os
import tempfile
from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from apps.api.config import get_settings
from apps.api.db.models import Base
from apps.api.db.session import get_session
from apps.api.main import create_app

_DOCX_MIME = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
)


@pytest.fixture
async def client(tmp_path) -> AsyncIterator[AsyncClient]:
    os.environ["MEDIA_ROOT"] = str(tmp_path / "media")
    get_settings.cache_clear()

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
        yield ac

    await engine.dispose()
    os.unlink(db_path)
    get_settings.cache_clear()


async def _signup(client: AsyncClient, email: str) -> dict[str, str]:
    r = await client.post(
        "/auth/signup", json={"email": email, "password": "longenough123"}
    )
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


async def _upload(
    client: AsyncClient,
    headers: dict[str, str],
    *,
    text: bytes = b"Soderzhanie metodicheskogo materiala.",
    title: str = "Методичка",
    material_type: str = "methodichka",
    scope: str = "general",
    subject: str | None = None,
    grade_level: int | None = None,
    topic_tag: str | None = None,
    content_type: str = "text/plain",
):
    data: dict[str, str] = {
        "title": title,
        "material_type": material_type,
        "scope": scope,
    }
    if subject is not None:
        data["subject"] = subject
    if grade_level is not None:
        data["grade_level"] = str(grade_level)
    if topic_tag is not None:
        data["topic_tag"] = topic_tag
    return await client.post(
        "/methodical/upload",
        headers=headers,
        files={"file": ("m.txt", text, content_type)},
        data=data,
    )


async def test_upload_txt_happy(client: AsyncClient) -> None:
    headers = await _signup(client, "up@example.com")
    r = await _upload(client, headers)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["title"] == "Методичка"
    assert body["source_type"] == "txt"
    assert body["scope"] == "general"
    assert body["subject"] is None
    assert body["char_count"] > 0
    assert body["truncated"] is False
    assert body["has_blob"] is True


async def test_upload_unsupported_mime_415(client: AsyncClient) -> None:
    headers = await _signup(client, "mime@example.com")
    r = await _upload(client, headers, content_type="application/pdf")
    assert r.status_code == 415


async def test_upload_too_large_413(client: AsyncClient) -> None:
    headers = await _signup(client, "big@example.com")
    big = b"a" * (2 * 1024 * 1024 + 1)
    r = await _upload(client, headers, text=big)
    assert r.status_code == 413


async def test_upload_truncates_over_max_chars(client: AsyncClient) -> None:
    headers = await _signup(client, "trunc@example.com")
    long_text = ("я" * 7000).encode("utf-8")
    r = await _upload(client, headers, text=long_text)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["truncated"] is True
    assert body["char_count"] == 6000


async def test_scope_subject_requires_subject_422(client: AsyncClient) -> None:
    headers = await _signup(client, "subj@example.com")
    r = await _upload(client, headers, scope="subject", subject=None)
    assert r.status_code == 422


async def test_scope_general_nulls_subject(client: AsyncClient) -> None:
    headers = await _signup(client, "gen@example.com")
    # subject supplied but scope=general → normalized to NULL.
    r = await _upload(client, headers, scope="general", subject="math")
    assert r.status_code == 201, r.text
    assert r.json()["subject"] is None


async def test_invalid_material_type_422(client: AsyncClient) -> None:
    headers = await _signup(client, "type@example.com")
    r = await _upload(client, headers, material_type="bogus")
    assert r.status_code == 422


async def test_list_and_filters(client: AsyncClient) -> None:
    headers = await _signup(client, "list@example.com")
    await _upload(client, headers, title="Общие требования", scope="general")
    await _upload(
        client,
        headers,
        title="Математика 6 пропорции",
        material_type="ktp",
        scope="subject",
        subject="math",
        grade_level=6,
        topic_tag="пропорции",
    )

    all_r = await client.get("/methodical", headers=headers)
    assert all_r.status_code == 200
    assert len(all_r.json()) == 2

    subj_r = await client.get("/methodical?subject=math", headers=headers)
    assert [m["title"] for m in subj_r.json()] == ["Математика 6 пропорции"]

    grade_r = await client.get("/methodical?grade=6", headers=headers)
    assert len(grade_r.json()) == 1

    type_r = await client.get("/methodical?material_type=ktp", headers=headers)
    assert len(type_r.json()) == 1

    scope_r = await client.get("/methodical?scope=general", headers=headers)
    assert len(scope_r.json()) == 1

    q_r = await client.get("/methodical?q=пропорции", headers=headers)
    assert len(q_r.json()) == 1


async def test_get_detail_returns_extracted_text(client: AsyncClient) -> None:
    headers = await _signup(client, "detail@example.com")
    up = await _upload(client, headers, text=b"Konkretnyy tekst materiala.")
    mid = up.json()["id"]
    r = await client.get(f"/methodical/{mid}", headers=headers)
    assert r.status_code == 200
    assert "Konkretnyy" in r.json()["extracted_text"]


async def test_patch_updates_metadata(client: AsyncClient) -> None:
    headers = await _signup(client, "patch@example.com")
    up = await _upload(client, headers)
    mid = up.json()["id"]
    r = await client.patch(
        f"/methodical/{mid}",
        headers=headers,
        json={"title": "Новое имя", "topic_tag": "дроби"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["title"] == "Новое имя"
    assert r.json()["topic_tag"] == "дроби"


async def test_delete_then_404(client: AsyncClient) -> None:
    headers = await _signup(client, "del@example.com")
    up = await _upload(client, headers)
    mid = up.json()["id"]
    d = await client.delete(f"/methodical/{mid}", headers=headers)
    assert d.status_code == 204
    g = await client.get(f"/methodical/{mid}", headers=headers)
    assert g.status_code == 404


async def test_ownership_cross_user_404(client: AsyncClient) -> None:
    a = await _signup(client, "owner@example.com")
    b = await _signup(client, "intruder@example.com")
    up = await _upload(client, a)
    mid = up.json()["id"]
    r = await client.get(f"/methodical/{mid}", headers=b)
    assert r.status_code == 404
    d = await client.delete(f"/methodical/{mid}", headers=b)
    assert d.status_code == 404


async def test_download_returns_original(client: AsyncClient) -> None:
    headers = await _signup(client, "dl@example.com")
    up = await _upload(client, headers, text=b"Original bytes here.")
    mid = up.json()["id"]
    r = await client.get(f"/methodical/{mid}/download", headers=headers)
    assert r.status_code == 200
    assert r.content == b"Original bytes here."
