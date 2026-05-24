"""Integration tests for share links — per-variant card (Stage A)."""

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

    from apps.api.pipeline import job_runner
    monkeypatch.setattr(job_runner, "_async_session_factory", lambda: session_factory)

    app = create_app()
    app.dependency_overrides[get_session] = override_get_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        ac.app = app  # type: ignore[attr-defined]
        ac.session_factory = session_factory  # type: ignore[attr-defined]
        yield ac

    pending = list(getattr(app.state, "background_tasks", {}).values())
    if pending:
        await asyncio.wait(pending, timeout=120)
    await engine.dispose()
    os.unlink(db_path)


async def _drain_background_tasks(client: AsyncClient) -> None:
    app = getattr(client, "app", None)
    if app is None:
        return
    pending = list(getattr(app.state, "background_tasks", {}).values())
    if pending:
        await asyncio.wait(pending, timeout=120)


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


async def _seed_variant_set(
    session_factory: async_sessionmaker,
    user_id: int,
    *,
    title: str = "Seeded share test",
    status: str = "ok",
    draft: bool = False,
) -> tuple[int, list[int]]:
    """Insert task + variant_set + variants without running the pipeline."""
    from apps.api.db.models import Task, Variant, VariantSet

    judge_payload = (
        {"draft": True, "structural": {"pass": True}}
        if draft
        else {"structural": {"pass": True}}
    )

    async with session_factory() as session:
        task = Task(
            user_id=user_id,
            title=title,
            subject="math",
            original_text="2+2",
            source_type="text",
        )
        session.add(task)
        await session.flush()

        vs = VariantSet(
            task_id=task.id,
            n_variants=3,
            params_json={},
            policy_name="math",
            policy_version="1.0.0",
            prompt_versions_json={},
            status=status,
        )
        session.add(vs)
        await session.flush()

        variant_ids: list[int] = []
        for i in range(3):
            v = Variant(
                variant_set_id=vs.id,
                idx=i,
                content=f"Variant body {i + 1}",
                answer=f"ans{i + 1}",
                judge_results_json=judge_payload,
            )
            session.add(v)
            await session.flush()
            variant_ids.append(v.id)
        await session.commit()
        return vs.id, variant_ids


async def _user_id_for_email(
    session_factory: async_sessionmaker,
    email: str,
) -> int:
    from apps.api.db.models import User
    from sqlalchemy import select

    async with session_factory() as session:
        user = (
            await session.execute(select(User).where(User.email == email))
        ).scalar_one()
        return user.id


async def _create_task_and_variants(client: AsyncClient, headers: dict) -> tuple[int, list[int]]:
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

    job_r = None
    for _ in range(300):
        job_r = await client.get(f"/generation_jobs/{job_id}", headers=headers)
        assert job_r.status_code == 200, job_r.text
        if job_r.json()["status"] in ("ok", "failed"):
            break
        await asyncio.sleep(0.2)
    assert job_r is not None
    assert job_r.json()["status"] == "ok", job_r.text
    await _drain_background_tasks(client)

    vs_get = await client.get(f"/variant_sets/{variant_set_id}", headers=headers)
    assert vs_get.status_code == 200
    variant_ids = [v["id"] for v in vs_get.json()["variants"]]
    assert len(variant_ids) == 3
    return variant_set_id, variant_ids


async def test_create_and_read_variant_card_share_seeded(client: AsyncClient) -> None:
    """Share card flow without generation pipeline (avoids sqlite lock in CI)."""
    session_factory = client.session_factory  # type: ignore[attr-defined]
    email = "shareseed@example.com"
    token = await _signup(client, email)
    headers = await _auth(token)
    user_id = await _user_id_for_email(session_factory, email)
    _vs_id, variant_ids = await _seed_variant_set(session_factory, user_id)
    variant_id = variant_ids[0]

    create_r = await client.post(
        f"/variants/{variant_id}/share_links",
        headers=headers,
        json={},
    )
    assert create_r.status_code == 201, create_r.text
    slug = create_r.json()["slug"]
    assert slug
    assert f"/share/{slug}" in create_r.json()["url"]

    public_r = await client.get(f"/share/{slug}")
    assert public_r.status_code == 200
    body = public_r.json()
    assert body["kind"] == "variant_card"
    assert body["title"] == "Seeded share test"
    assert body["variant_index"] >= 1
    assert body["show_variant_number"] is False
    assert "content" in body
    assert "answer" not in body
    assert "variants" not in body
    assert "original_text" not in body
    assert body["view_count"] == 1

    public_r2 = await client.get(f"/share/{slug}")
    assert public_r2.json()["view_count"] == 2

    views_before_pdf = public_r2.json()["view_count"]
    pdf_r = await client.get(f"/share/{slug}/pdf")
    assert pdf_r.status_code == 200, pdf_r.text
    assert pdf_r.headers["content-type"] == "application/pdf"
    assert pdf_r.content[:4] == b"%PDF"
    assert "attachment" in pdf_r.headers.get("content-disposition", "")

    docx_r = await client.get(f"/share/{slug}/docx")
    assert docx_r.status_code == 200, docx_r.text
    assert "wordprocessingml" in docx_r.headers["content-type"]
    assert docx_r.content[:2] == b"PK"
    assert "attachment" in docx_r.headers.get("content-disposition", "")
    assert docx_r.headers["content-disposition"].endswith(".docx\"")

    # PDF download must not inflate view_count (only the next JSON GET adds +1).
    public_r3 = await client.get(f"/share/{slug}")
    assert public_r3.json()["view_count"] == views_before_pdf + 1


async def test_share_pdf_cyrillic_title_in_filename(client: AsyncClient) -> None:
    """Regression: Cyrillic task titles must not 500 Content-Disposition encoding."""
    session_factory = client.session_factory  # type: ignore[attr-defined]
    email = "sharecyr@example.com"
    token = await _signup(client, email)
    headers = await _auth(token)
    user_id = await _user_id_for_email(session_factory, email)
    _vs_id, variant_ids = await _seed_variant_set(
        session_factory, user_id, title="Английский 5 класс"
    )
    variant_id = variant_ids[0]

    create_r = await client.post(
        f"/variants/{variant_id}/share_links",
        headers=headers,
        json={},
    )
    assert create_r.status_code == 201, create_r.text
    slug = create_r.json()["slug"]

    pdf_r = await client.get(f"/share/{slug}/pdf")
    assert pdf_r.status_code == 200, pdf_r.text
    assert pdf_r.content[:4] == b"%PDF"
    cd = pdf_r.headers.get("content-disposition", "")
    assert "filename" in cd.lower()

    docx_r = await client.get(f"/share/{slug}/docx")
    assert docx_r.status_code == 200, docx_r.text
    assert docx_r.content[:2] == b"PK"


@pytest.mark.skip(reason="sqlite job_runner lock; run manually when needed")
async def test_create_and_read_variant_card_share_pipeline(client: AsyncClient) -> None:
    token = await _signup(client, "sharepipe@example.com")
    headers = await _auth(token)
    _vs_id, variant_ids = await _create_task_and_variants(client, headers)
    variant_id = variant_ids[0]

    create_r = await client.post(
        f"/variants/{variant_id}/share_links",
        headers=headers,
        json={},
    )
    assert create_r.status_code == 201, create_r.text
    slug = create_r.json()["slug"]

    public_r = await client.get(f"/share/{slug}")
    assert public_r.status_code == 200
    body = public_r.json()
    assert body["kind"] == "variant_card"
    assert "answer" not in body


async def test_legacy_share_links_post_410(client: AsyncClient) -> None:
    session_factory = client.session_factory  # type: ignore[attr-defined]
    email = "sharelegacy@example.com"
    token = await _signup(client, email)
    headers = await _auth(token)
    user_id = await _user_id_for_email(session_factory, email)
    vs_id, _ = await _seed_variant_set(session_factory, user_id)

    r = await client.post(
        "/share_links",
        headers=headers,
        json={"variant_set_id": vs_id},
    )
    assert r.status_code == 410


async def test_legacy_public_share_strips_answers(client: AsyncClient) -> None:
    from apps.api.db.models import SHARE_KIND_VARIANT_SET_LEGACY, ShareLink

    session_factory = client.session_factory  # type: ignore[attr-defined]
    email = "sharelegacyget@example.com"
    await _signup(client, email)
    user_id = await _user_id_for_email(session_factory, email)
    vs_id, _ = await _seed_variant_set(session_factory, user_id)

    async with session_factory() as session:
        link = ShareLink(
            variant_set_id=vs_id,
            slug="legacyslug01",
            share_kind=SHARE_KIND_VARIANT_SET_LEGACY,
            include_answers=False,
        )
        session.add(link)
        await session.commit()

    public_r = await client.get("/share/legacyslug01")
    assert public_r.status_code == 200
    body = public_r.json()
    assert body["kind"] == "variant_set_legacy"
    assert len(body["variants"]) == 3
    assert "original_text" not in body
    for v in body["variants"]:
        assert "answer" not in v


async def test_public_share_unknown_slug_404(client: AsyncClient) -> None:
    r = await client.get("/share/nonexistent-slug-xyz")
    assert r.status_code == 404


async def test_share_before_variant_set_ready_409(client: AsyncClient) -> None:
    session_factory = client.session_factory  # type: ignore[attr-defined]
    email = "sharepending@example.com"
    token = await _signup(client, email)
    headers = await _auth(token)
    user_id = await _user_id_for_email(session_factory, email)
    _vs_id, variant_ids = await _seed_variant_set(
        session_factory, user_id, status="ok", draft=True
    )

    r = await client.post(
        f"/variants/{variant_ids[0]}/share_links",
        headers=headers,
        json={},
    )
    assert r.status_code == 409
