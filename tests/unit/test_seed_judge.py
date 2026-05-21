"""Unit tests for `apps.api.seed.judge_user` — idempotency + correctness.

P0-4 from the 2026-05-21 project review. The seed must be safe to run
N times: one User, one Task, one VariantSet, exactly K Variants — never
2× anything.

We use the same in-memory aiosqlite + Base.metadata.create_all approach
as test_job_runner.py to avoid touching real Postgres.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    async_sessionmaker,
    create_async_engine,
)

from apps.api.db.models import Base, Task, User, Variant, VariantSet
from apps.api.seed import judge_user as seed


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    eng = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest.fixture(autouse=True)
def _override_session_factory(
    monkeypatch: pytest.MonkeyPatch, engine: AsyncEngine
) -> None:
    """Force seed.judge_user._async_session_factory() to use the test engine."""
    factory = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(seed, "_async_session_factory", lambda: factory)


@pytest.mark.fast
async def test_seed_creates_user_and_library_on_first_run(
    engine: AsyncEngine,
) -> None:
    """First run on an empty DB creates exactly: 1 User, 1 Task, 1 VariantSet, 3 Variants."""
    await seed.seed_judge_user()

    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as s:
        users = (await s.execute(select(User))).scalars().all()
        assert len(users) == 1
        assert users[0].email == seed.JUDGE_EMAIL

        tasks = (await s.execute(select(Task))).scalars().all()
        assert len(tasks) == 1
        assert tasks[0].user_id == users[0].id
        assert tasks[0].subject == "math"  # m01 is math
        assert tasks[0].pinned is True
        assert "demo" in tasks[0].tags and "judge" in tasks[0].tags

        sets = (await s.execute(select(VariantSet))).scalars().all()
        assert len(sets) == 1
        assert sets[0].task_id == tasks[0].id
        assert sets[0].n_variants == 3
        assert sets[0].status == "ok"
        assert sets[0].policy_name == seed.DEFAULT_POLICY_NAME

        variants = (await s.execute(select(Variant))).scalars().all()
        assert len(variants) == 3
        # Index uniqueness: 0, 1, 2.
        assert sorted(v.idx for v in variants) == [0, 1, 2]
        # Each variant has a populated judge_results bundle (not None).
        for v in variants:
            assert v.judge_results_json is not None
            assert "decision" in v.judge_results_json


@pytest.mark.fast
async def test_seed_is_idempotent_across_repeated_runs(
    engine: AsyncEngine,
) -> None:
    """Running the seed multiple times must NOT duplicate rows.

    Repro the operator scenario: `make seed-judge` is in a deploy chain
    that runs every container start. Without idempotency, each restart
    would add another (Task, VariantSet, 3 Variants) tuple.
    """
    await seed.seed_judge_user()
    await seed.seed_judge_user()
    await seed.seed_judge_user()

    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as s:
        assert len((await s.execute(select(User))).scalars().all()) == 1
        assert len((await s.execute(select(Task))).scalars().all()) == 1
        assert len((await s.execute(select(VariantSet))).scalars().all()) == 1
        assert len((await s.execute(select(Variant))).scalars().all()) == 3


@pytest.mark.fast
async def test_seed_password_can_be_verified(engine: AsyncEngine) -> None:
    """Sanity: the seeded password hash actually validates against 'judge'.

    Without this, a typo in the seed could silently lock judges out.
    """
    from apps.api.auth.hashing import verify_password

    await seed.seed_judge_user()

    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as s:
        user = (
            await s.execute(select(User).where(User.email == seed.JUDGE_EMAIL))
        ).scalar_one()
        assert verify_password(seed.JUDGE_PASSWORD, user.password_hash) is True
        # And a wrong password fails — guard against accidentally-stored plaintext.
        assert verify_password("wrong", user.password_hash) is False
