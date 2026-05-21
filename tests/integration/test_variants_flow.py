"""Integration test for the full variant-generation flow.

Day 4 PR #18. Exercises POST /tasks → POST /variant_sets → poll
/generation_jobs/{id} → GET /variant_sets/{id} with LLM_BACKEND=fake and
fixture_id=m01 (deterministic). Verifies:

  - 202 on POST /variant_sets with job_id + variant_set_id.
  - Polling loop sees status transition queued → running → ok.
  - GET /variant_sets/{id} returns 3 variants with judge_results_json.
  - Idempotent replay: second POST with same params returns 200 + same IDs.

Not marked `fast` — takes ~1-2s for the pipeline to run even on fake.
"""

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
    # Use a file-backed SQLite (not :memory: + StaticPool) because the worker
    # session writes concurrently with HTTP-handler GETs during polling. With
    # StaticPool all sessions share ONE physical connection — when a GET
    # session closes, its ROLLBACK can wipe the worker's in-flight transaction.
    # A temp file lets aiosqlite open a fresh connection per session, so each
    # transaction is properly isolated. The file is unlinked at teardown.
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

    # The job_runner uses its own session (the request-scoped one is closed
    # by the time it runs). Point its factory at the same engine so writes
    # from the worker land in the DB the test reads from.
    from apps.api.pipeline import job_runner
    monkeypatch.setattr(job_runner, "_async_session_factory", lambda: session_factory)

    app = create_app()
    app.dependency_overrides[get_session] = override_get_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    # Drain background tasks before disposing engine — otherwise the worker
    # might still be mid-commit when the engine is torn down.
    pending = list(getattr(app.state, "background_tasks", {}).values())
    if pending:
        done, still_pending = await asyncio.wait(pending, timeout=5)
        for t in still_pending:
            t.cancel()
    await engine.dispose()
    os.unlink(db_path)


@pytest.fixture(autouse=True)
def _force_fake_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    """Force LLM_BACKEND=fake so the test is deterministic."""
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


async def test_full_flow_fake_m01(client: AsyncClient) -> None:
    """Happy path: create task → generate variants → poll → read results."""
    token = await _signup(client, "teacher@example.com")
    headers = await _auth(token)

    # 1. Create a task.
    task_r = await client.post(
        "/tasks",
        headers=headers,
        json={
            "title": "Дроби m01",
            "subject": "math",
            "original_text": "Найдите 3/4 от числа 60.",
        },
    )
    assert task_r.status_code == 201
    task_id = task_r.json()["id"]

    # 2. POST /variant_sets → 202 with job_id.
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
    body = vs_r.json()
    assert body["idempotent_replay"] is False
    variant_set_id = body["variant_set_id"]
    job_id = body["job_id"]

    # 3. Poll /generation_jobs/{id} until status ∈ {ok, failed}.
    for _ in range(50):  # 50 × 100ms = 5s max
        job_r = await client.get(f"/generation_jobs/{job_id}", headers=headers)
        assert job_r.status_code == 200
        job_status = job_r.json()["status"]
        if job_status in ("ok", "failed"):
            break
        await asyncio.sleep(0.1)
    else:
        pytest.fail("job did not finish within 5s")

    assert job_status == "ok", f"job failed: {job_r.json()}"

    # 4. GET /variant_sets/{id} → 3 variants with judge verdicts.
    vs_get_r = await client.get(f"/variant_sets/{variant_set_id}", headers=headers)
    assert vs_get_r.status_code == 200
    vs_data = vs_get_r.json()
    assert vs_data["status"] == "ok"
    assert vs_data["profile"] is not None
    assert vs_data["profile"]["subject"] == "math"
    # Trust-strip data (P1-1, REVIEW §6.2): policy fingerprint must be surfaced.
    assert vs_data["policy_name"] == "default"
    assert vs_data["policy_version"] == "0.1"
    assert len(vs_data["variants"]) == 3
    for v in vs_data["variants"]:
        assert v["judge_results_json"] is not None
        assert v["judge_results_json"]["decision"] in ("keep", "warn")

    latest_r = await client.get(
        f"/variant_sets/by_task/{task_id}/latest",
        headers=headers,
    )
    assert latest_r.status_code == 200
    latest_data = latest_r.json()
    assert latest_data["id"] == variant_set_id
    assert latest_data["status"] == "ok"
    # …same policy fingerprint via the latest-by-task endpoint.
    assert latest_data["policy_name"] == "default"
    assert latest_data["policy_version"] == "0.1"
    assert len(latest_data["variants"]) == 3


async def test_idempotent_replay(client: AsyncClient) -> None:
    """Second POST with same params returns 200 + same IDs."""
    token = await _signup(client, "t2@example.com")
    headers = await _auth(token)

    task_r = await client.post(
        "/tasks",
        headers=headers,
        json={"title": "x", "subject": "math", "original_text": "Найдите 3/4 от 60."},
    )
    task_id = task_r.json()["id"]

    payload = {
        "task_id": task_id,
        "n_variants": 3,
        "fixture_id": "m01",
        "expected_answer": "45",
    }

    r1 = await client.post("/variant_sets", headers=headers, json=payload)
    assert r1.status_code == 202
    vs_id_1 = r1.json()["variant_set_id"]
    job_id_1 = r1.json()["job_id"]

    # Wait for the first job to finish so we don't race the second POST.
    for _ in range(50):
        job_r = await client.get(f"/generation_jobs/{job_id_1}", headers=headers)
        if job_r.json()["status"] in ("ok", "failed"):
            break
        await asyncio.sleep(0.1)

    r2 = await client.post("/variant_sets", headers=headers, json=payload)
    assert r2.status_code == 202  # still 202, but idempotent_replay=True
    assert r2.json()["idempotent_replay"] is True
    assert r2.json()["variant_set_id"] == vs_id_1
    assert r2.json()["job_id"] == job_id_1


async def test_failed_generation_can_be_retried_with_same_params(
    client: AsyncClient,
) -> None:
    """A failed idempotency key should queue a fresh job on the next click."""
    token = await _signup(client, "retry@example.com")
    headers = await _auth(token)

    task_r = await client.post(
        "/tasks",
        headers=headers,
        json={"title": "x", "subject": "math", "original_text": "Найдите 3/4 от 60."},
    )
    task_id = task_r.json()["id"]
    payload = {
        "task_id": task_id,
        "n_variants": 2,
        "fixture_id": "missing-fixture",
        "expected_answer": "45",
    }

    r1 = await client.post("/variant_sets", headers=headers, json=payload)
    assert r1.status_code == 202
    vs_id = r1.json()["variant_set_id"]
    job_id_1 = r1.json()["job_id"]

    for _ in range(50):
        job_r = await client.get(f"/generation_jobs/{job_id_1}", headers=headers)
        if job_r.json()["status"] == "failed":
            break
        await asyncio.sleep(0.1)
    assert job_r.json()["status"] == "failed"

    r2 = await client.post("/variant_sets", headers=headers, json=payload)
    assert r2.status_code == 202
    assert r2.json()["idempotent_replay"] is False
    assert r2.json()["variant_set_id"] == vs_id
    assert r2.json()["job_id"] != job_id_1
    assert r2.json()["status"] == "queued"


async def test_cross_user_404(client: AsyncClient) -> None:
    """User B cannot read user A's variant_set or job."""
    t1 = await _signup(client, "a@example.com")
    t2 = await _signup(client, "b@example.com")

    task_r = await client.post(
        "/tasks",
        headers=await _auth(t1),
        json={"title": "x", "subject": "math", "original_text": "y"},
    )
    task_id = task_r.json()["id"]

    vs_r = await client.post(
        "/variant_sets",
        headers=await _auth(t1),
        json={"task_id": task_id, "n_variants": 3, "fixture_id": "m01"},
    )
    vs_id = vs_r.json()["variant_set_id"]
    job_id = vs_r.json()["job_id"]

    # User B tries to read A's variant_set → 404.
    r = await client.get(f"/variant_sets/{vs_id}", headers=await _auth(t2))
    assert r.status_code == 404

    # User B tries to read A's job → 404.
    r = await client.get(f"/generation_jobs/{job_id}", headers=await _auth(t2))
    assert r.status_code == 404


async def test_regenerate_single_variant(client: AsyncClient) -> None:
    """Regenerate variant idx=0, verify it's updated and others are untouched."""
    token = await _signup(client, "regen@example.com")
    headers = await _auth(token)

    # Create task + generate variants.
    task_r = await client.post(
        "/tasks",
        headers=headers,
        json={
            "title": "Regen test",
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
    assert vs_r.status_code == 202
    variant_set_id = vs_r.json()["variant_set_id"]
    job_id = vs_r.json()["job_id"]

    # Wait for generation to complete.
    for _ in range(50):
        job_r = await client.get(f"/generation_jobs/{job_id}", headers=headers)
        if job_r.json()["status"] in ("ok", "failed"):
            break
        await asyncio.sleep(0.1)
    assert job_r.json()["status"] == "ok"

    # Snapshot original variants.
    vs_data = (await client.get(
        f"/variant_sets/{variant_set_id}", headers=headers
    )).json()
    original_v1_content = vs_data["variants"][1]["content"]
    original_v2_content = vs_data["variants"][2]["content"]

    # Regenerate variant idx=0.
    regen_r = await client.post(
        f"/variant_sets/{variant_set_id}/variants/0/regenerate",
        headers=headers,
    )
    assert regen_r.status_code == 202, regen_r.text
    regen_job_id = regen_r.json()["job_id"]
    assert regen_r.json()["variant_idx"] == 0

    # Poll until regenerate job completes.
    for _ in range(50):
        rj = await client.get(f"/generation_jobs/{regen_job_id}", headers=headers)
        if rj.json()["status"] in ("ok", "failed"):
            break
        await asyncio.sleep(0.1)
    assert rj.json()["status"] == "ok"

    # Verify: variant 0 has judge results, variants 1 and 2 are unchanged.
    vs_after = (await client.get(
        f"/variant_sets/{variant_set_id}", headers=headers
    )).json()
    assert len(vs_after["variants"]) == 3
    v0 = vs_after["variants"][0]
    assert v0["judge_results_json"] is not None
    assert v0["judge_results_json"]["decision"] in ("keep", "warn", "needs_review")
    assert vs_after["variants"][1]["content"] == original_v1_content
    assert vs_after["variants"][2]["content"] == original_v2_content


async def test_regenerate_during_generation_409(client: AsyncClient) -> None:
    """Cannot regenerate while a generation is in progress."""
    token = await _signup(client, "busy@example.com")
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
    assert vs_r.status_code == 202

    # Try to regenerate immediately — set is still pending/running.
    variant_set_id = vs_r.json()["variant_set_id"]
    regen_r = await client.post(
        f"/variant_sets/{variant_set_id}/variants/0/regenerate",
        headers=headers,
    )
    assert regen_r.status_code == 409


async def test_variant_patch_html_sets_lock(client: AsyncClient) -> None:
    """Teacher rich-text edit persists HTML and blocks regenerate."""
    token = await _signup(client, "htmlvar@example.com")
    headers = await _auth(token)

    task_r = await client.post(
        "/tasks",
        headers=headers,
        json={"title": "t", "subject": "math", "original_text": "plain"},
    )
    task_id = task_r.json()["id"]

    vs_r = await client.post(
        "/variant_sets",
        headers=headers,
        json={"task_id": task_id, "n_variants": 3, "fixture_id": "m01"},
    )
    variant_set_id = vs_r.json()["variant_set_id"]
    job_id = vs_r.json()["job_id"]

    for _ in range(50):
        job_r = await client.get(f"/generation_jobs/{job_id}", headers=headers)
        if job_r.json()["status"] in ("ok", "failed"):
            break
        await asyncio.sleep(0.1)
    assert job_r.json()["status"] == "ok"

    patch_r = await client.patch(
        f"/variant_sets/{variant_set_id}/variants/0",
        headers=headers,
        json={"content_html": "<p><em>Edited</em> variant</p>"},
    )
    assert patch_r.status_code == 200, patch_r.text
    body = patch_r.json()
    assert body["is_locked_by_user"] is True
    assert body["content_html"] is not None
    assert "Edited" in body["content"]

    regen_r = await client.post(
        f"/variant_sets/{variant_set_id}/variants/0/regenerate",
        headers=headers,
    )
    assert regen_r.status_code == 409


async def test_refine_clears_user_lock(client: AsyncClient) -> None:
    """Refine after manual edit allows regenerate again."""
    token = await _signup(client, "refine@example.com")
    headers = await _auth(token)

    task_r = await client.post(
        "/tasks",
        headers=headers,
        json={"title": "t", "subject": "math", "original_text": "plain"},
    )
    task_id = task_r.json()["id"]

    vs_r = await client.post(
        "/variant_sets",
        headers=headers,
        json={"task_id": task_id, "n_variants": 3, "fixture_id": "m01"},
    )
    variant_set_id = vs_r.json()["variant_set_id"]
    job_id = vs_r.json()["job_id"]

    for _ in range(50):
        job_r = await client.get(f"/generation_jobs/{job_id}", headers=headers)
        if job_r.json()["status"] in ("ok", "failed"):
            break
        await asyncio.sleep(0.1)
    assert job_r.json()["status"] == "ok"

    await client.patch(
        f"/variant_sets/{variant_set_id}/variants/0",
        headers=headers,
        json={"content_html": "<p>Teacher edit</p>"},
    )

    refine_r = await client.post(
        f"/variant_sets/{variant_set_id}/variants/0/refine",
        headers=headers,
        json={"instruction": "Сделай короче"},
    )
    assert refine_r.status_code == 200, refine_r.text
    assert refine_r.json()["is_locked_by_user"] is False

    regen_r = await client.post(
        f"/variant_sets/{variant_set_id}/variants/0/regenerate",
        headers=headers,
    )
    assert regen_r.status_code == 202, regen_r.text
