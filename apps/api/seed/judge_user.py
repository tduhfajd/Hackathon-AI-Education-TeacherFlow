"""Seed script — judge user with one ready Task in their library.

P0-4 from the 2026-05-21 project review (`docs/REVIEW-2026-05-21.md`):
hackathon judges should be able to log in and see a working example
within ~30 seconds, without registering, without typing a task, without
waiting on live LLM calls.

Idempotent — safe to re-run any number of times. On every run:

  1. Ensure user `judge@teacherflow.ru` (password `judge`) exists.
  2. If they have NO tasks yet — create one Task + one VariantSet +
     N Variant rows from `apps.api.demo.fixtures.load_demo_fixture("m01")`.
  3. If they already have tasks — leave them alone.

This script is intended for local/staging where seeding a fixed-password
demo account is acceptable. Do NOT run in production tenant data.

Usage:
    python -m apps.api.seed.judge_user

CI / Makefile entrypoint:
    make seed-judge

Crashes loudly on DB errors so a `make seed` chain stops, not silently
masks a wiring problem.
"""

from __future__ import annotations

import asyncio
import logging
import sys
from typing import Final

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.auth.hashing import hash_password
from apps.api.db.models import Task, User, Variant, VariantSet
from apps.api.db.session import _async_session_factory
from apps.api.demo.fixtures import load_demo_fixture

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="[%(name)s] %(message)s")

# These are public, low-stakes demo credentials for hackathon judging.
# Do not reuse anywhere production-adjacent.
JUDGE_EMAIL: Final[str] = "judge@teacherflow.ru"
JUDGE_PASSWORD: Final[str] = "judge"

# Demo fixture used to populate the judge's pre-seeded library entry.
# Whatever m01 currently is — if you change m01, the judge sees the new one.
DEMO_FIXTURE_ID: Final[str] = "m01"

# Mirror of the convention used by `apps/api/routes/variants.py` for now;
# revisit when YAML policies land (P1-4).
DEFAULT_POLICY_NAME: Final[str] = "default"
DEFAULT_POLICY_VERSION: Final[str] = "0.1"


async def _ensure_judge_user(session: AsyncSession) -> User:
    """Idempotent INSERT of the judge user. Returns the row either way."""
    stmt = select(User).where(User.email == JUDGE_EMAIL)
    user = (await session.execute(stmt)).scalar_one_or_none()
    if user is not None:
        logger.info("user already present id=%s email=%s", user.id, user.email)
        return user

    user = User(email=JUDGE_EMAIL, password_hash=hash_password(JUDGE_PASSWORD))
    session.add(user)
    await session.flush()  # populate user.id
    logger.info("created user id=%s email=%s", user.id, user.email)
    return user


async def _seed_demo_library(session: AsyncSession, user: User) -> None:
    """If the judge has no tasks, create one ready Task with N variants.

    We populate from the M01 demo fixture so the data on screen matches
    what the rest of the demo (`DEMO_MODE=true`) would show — judges
    don't see a different example here vs. there.
    """
    count_stmt = select(Task.id).where(Task.user_id == user.id).limit(1)
    existing = (await session.execute(count_stmt)).first()
    if existing is not None:
        logger.info("user already has at least one task — skipping seed library")
        return

    payload = load_demo_fixture(DEMO_FIXTURE_ID)
    reference_text = payload.variants.variants[0].text  # use variant 0 as the reference

    task = Task(
        user_id=user.id,
        title="Демо: дроби (готовый пример для жюри)",
        subject=payload.profile.subject,
        source_type="text",
        original_text=reference_text,
        analyzed_json=payload.profile.model_dump(),
        tags=["demo", "judge"],
        pinned=True,
    )
    session.add(task)
    await session.flush()

    # Cap to 3 to keep the library tile compact and load instantly.
    n_variants = min(3, len(payload.variants.variants))

    variant_set = VariantSet(
        task_id=task.id,
        n_variants=n_variants,
        params_json={"n_variants": n_variants, "seeded": True},
        policy_name=DEFAULT_POLICY_NAME,
        policy_version=DEFAULT_POLICY_VERSION,
        prompt_versions_json={},
        analyzed_profile_json=payload.profile.model_dump(),
        status="ok",
    )
    session.add(variant_set)
    await session.flush()

    for i in range(n_variants):
        v = payload.variants.variants[i]
        variant = Variant(
            variant_set_id=variant_set.id,
            idx=v.idx,
            content=v.text,
            answer=v.answer,
            judge_results_json={
                "structural": payload.structural_results[i].model_dump(by_alias=True),
                "difficulty": payload.difficulty_results[i].model_dump(by_alias=True),
                "semantic": payload.semantic_result.model_dump(by_alias=True),
                "decision": payload.decisions[i].decision,
                "pass_count": payload.decisions[i].pass_count,
                "reasons": payload.decisions[i].reasons,
            },
        )
        session.add(variant)

    logger.info(
        "seeded library task=%s variant_set=%s n_variants=%s",
        task.id, variant_set.id, n_variants,
    )


async def seed_judge_user() -> None:
    """End-to-end: ensure user, then ensure their library has the demo entry."""
    session_factory = _async_session_factory()
    async with session_factory() as session:
        async with session.begin():
            user = await _ensure_judge_user(session)
            await _seed_demo_library(session, user)


def main() -> int:
    try:
        asyncio.run(seed_judge_user())
    except Exception as e:  # noqa: BLE001 — script entrypoint, surface error
        logger.error("seed.judge_user failed: %s", e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
