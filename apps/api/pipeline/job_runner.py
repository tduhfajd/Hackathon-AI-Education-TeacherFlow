"""Async job runner — spawns asyncio.Task that wraps the sync pipeline.

Day 4 PR #18. CLAUDE.md §5 constraints:
  - Global asyncio.Semaphore(8) on all LLM-bound work.
  - Per-request wall-clock budget: 60 seconds (TimeoutError → job failed).
  - NO FastAPI BackgroundTasks (blocks worker), NO Celery (overkill).

The sync `run_pipeline()` from Day 3 is offloaded to a thread via
`asyncio.to_thread` so the event loop stays responsive. The Semaphore is
held around the whole thread call — that's coarse but correct: the
pipeline makes ~3+N LLM calls internally; serializing 8 concurrent
pipelines is the right granularity given each call already serializes on
the live HTTP client's connection pool.

The worker owns its OWN DB session (does NOT reuse the request-scoped
session, which is closed by the time the worker first runs). We use the
async session factory directly. Persistence layout:

  - variant_sets.analyzed_profile_json  ← result.profile dump
  - variant_sets.status                  ← 'ok' if all decisions ∈ {keep,warn}, else 'partial'
  - N rows in `variants` with idx, content, answer, judge_results_json
  - generation_jobs.status = 'ok' + finished_at + llm_wallclock_ms

On failure (LLMError / TimeoutError / anything else):
  - generation_jobs.status = 'failed' + error_code + error_detail
  - variant_sets.status = 'failed'
  - No variants are persisted.

`request_id` is captured as a string at spawn time, NOT read from
`request.state` inside the worker — the request scope is dead by then.
"""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime, timezone

from fastapi import FastAPI
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.config import get_settings
from apps.api.db.models import GenerationJob, Variant, VariantSet
from apps.api.db.session import _async_session_factory
from apps.api.demo.fixtures import load_demo_fixture
from apps.api.llm.base import LLMError
from apps.api.pipeline.orchestrator import (
    PipelineResult,
    SingleRegenerateResult,
    run_pipeline,
    run_single_regenerate,
)
from apps.api.pipeline.schemas import (
    AnalyzerOutput,
    GeneratedVariant,
    GeneratorOutput,
)

logger = logging.getLogger(__name__)

# CLAUDE.md §5 — global concurrency limit on LLM-bound work.
# Lazy per-loop construction: asyncio primitives bind to the running loop
# on first use, and pytest-asyncio creates a fresh loop per test. A
# module-level Semaphore would bind to the first loop ever seen and
# silently no-op on later loops (acquire() would return immediately on a
# dead semaphore in some Python versions, or block forever in others —
# both bad). Keying by `id(loop)` keeps prod (single loop forever) at one
# shared semaphore while letting each test run get a fresh one.
_LLM_SEMAPHORES: dict[int, asyncio.Semaphore] = {}
LLM_CONCURRENCY = get_settings().llm_concurrency


def _get_llm_semaphore() -> asyncio.Semaphore:
    loop = asyncio.get_running_loop()
    sem = _LLM_SEMAPHORES.get(id(loop))
    if sem is None:
        sem = asyncio.Semaphore(LLM_CONCURRENCY)
        _LLM_SEMAPHORES[id(loop)] = sem
    return sem


# CLAUDE.md §5 — per-request wall-clock budget. Module-level so tests can
# monkeypatch it to a small value (e.g. 0.05s) for the timeout-path test.
WALLCLOCK_SECONDS: float = get_settings().pipeline_wallclock_seconds


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def _mark_running(session: AsyncSession, job_id: int) -> None:
    await session.execute(
        update(GenerationJob)
        .where(GenerationJob.id == job_id)
        .values(status="running", started_at=_now())
    )
    await session.commit()


async def _update_step(session: AsyncSession, job_id: int, step: str) -> None:
    await session.execute(
        update(GenerationJob)
        .where(GenerationJob.id == job_id)
        .values(step=step)
    )
    await session.commit()


_DEMO_STEPS: list[tuple[str, float]] = [
    ("analyze", 0.4),
    ("generate", 0.6),
    ("judge_structural", 0.4),
    ("judge_difficulty", 0.4),
    ("judge_semantic", 0.4),
    ("save", 0.3),
]


async def _mark_failed(
    session: AsyncSession,
    job_id: int,
    variant_set_id: int,
    error_code: str,
    error_detail: str,
) -> None:
    """Persist a failure and clear started_at-to-finished_at on both rows.

    Truncate error_detail to keep the column from growing unboundedly with
    repeated Traceback dumps; full traceback is in the worker logs.
    """
    detail = error_detail[:2000]
    await session.execute(
        update(GenerationJob)
        .where(GenerationJob.id == job_id)
        .values(
            status="failed",
            error_code=error_code,
            error_detail=detail,
            finished_at=_now(),
        )
    )
    await session.execute(
        update(VariantSet)
        .where(VariantSet.id == variant_set_id)
        .values(status="failed")
    )
    await session.commit()


async def _mark_job_failed(
    session: AsyncSession,
    job_id: int,
    error_code: str,
    error_detail: str,
) -> None:
    """Mark only the job as failed (used by regenerate-single — the set is still ok)."""
    detail = error_detail[:2000]
    await session.execute(
        update(GenerationJob)
        .where(GenerationJob.id == job_id)
        .values(
            status="failed",
            error_code=error_code,
            error_detail=detail,
            finished_at=_now(),
        )
    )
    await session.commit()


# P0-1 (2026-05-21): when LLM_BACKEND=fake|recorded and a cassette for the
# user-supplied fixture_id is missing, surface a clear, actionable error
# instead of letting the raw "Fixture missing for backend=fake …" message
# leak to the UI. The marker substring is what FakeLLMClient._load_raw and
# RecordedLLMClient.call emit; we keep matching loose so a future rename
# of one of them doesn't silently regress the UX of the other.
_MISSING_CASSETTE_MARKERS = (
    # apps/api/llm/{fake,recorded}_client.py — top-level LLM client.
    "Fixture missing for backend=",
    "Cassette missing for prompt=",
    # apps/api/pipeline/{analyzer,generator,judges/*}.py — per-step JSON fixtures
    # used by tests and `LLM_BACKEND=fake`. Each raises e.g. "Analyzer fixture
    # missing: …", "Generator fixture missing: …", "DifficultyJudge fixture
    # missing: …". Suffix " fixture missing:" is stable across all five.
    " fixture missing:",
)


def _classify_llm_error(message: str) -> tuple[str, str]:
    """Return (error_code, friendly_detail) for LLMError text.

    For missing cassettes (fake/recorded backends without a recording for
    the supplied fixture_id) — surface a stable, actionable hint. For all
    other LLMError flavours — keep the original message and the legacy
    'llm_error' code so existing logging/metrics stay stable.
    """
    if any(marker in message for marker in _MISSING_CASSETTE_MARKERS):
        return (
            "missing_cassette",
            "Для пользовательского ввода нет кассеты или JSON-фикстуры. "
            "Переключите LLM_BACKEND=gigachat для живой генерации "
            "или DEMO_MODE=true для канонической демо-фикстуры (m01).",
        )
    return "llm_error", message


async def _persist_success(
    session: AsyncSession,
    variant_set_id: int,
    job_id: int,
    result: PipelineResult,
    elapsed_ms: int,
) -> None:
    """Write profile + variants + verdicts; mark job ok and set set.status.

    set.status = 'ok' if every variant's decision ∈ {keep, warn};
    'partial' if any are needs_review (which is what the orchestrator
    emits when repair retries are exhausted).
    """
    all_accepted = all(d.decision in ("keep", "warn") for d in result.decisions)
    set_status = "ok" if all_accepted else "partial"

    await session.execute(
        update(VariantSet)
        .where(VariantSet.id == variant_set_id)
        .values(
            analyzed_profile_json=result.profile.model_dump(),
            status=set_status,
        )
    )

    # Per-variant rows with the full judge verdict bundle. Set-level
    # semantic verdict is included on every variant for easier UI
    # rendering (avoids a JOIN to a hypothetical set-level table) — it's
    # tiny (a couple of fields) so the duplication cost is negligible.
    for v in result.variants.variants:
        decision = result.decisions[v.idx]
        variant_row = Variant(
            variant_set_id=variant_set_id,
            idx=v.idx,
            content=v.text,
            answer=v.answer,
            judge_results_json={
                "structural": result.structural_results[v.idx].model_dump(by_alias=True),
                "difficulty": result.difficulty_results[v.idx].model_dump(by_alias=True),
                "semantic": result.semantic_result.model_dump(by_alias=True),
                "decision": decision.decision,
                "pass_count": decision.pass_count,
                "reasons": decision.reasons,
            },
        )
        session.add(variant_row)

    await session.execute(
        update(GenerationJob)
        .where(GenerationJob.id == job_id)
        .values(
            status="ok",
            finished_at=_now(),
            llm_wallclock_ms=elapsed_ms,
        )
    )
    await session.commit()


async def _run_demo_job(
    *,
    session: AsyncSession,
    variant_set_id: int,
    job_id: int,
    n_variants: int,
    fixture_id: str,
) -> None:
    """Replay canned fixture with simulated pipeline steps for live demo."""
    settings = get_settings()
    # P0-2 (2026-05-21): DEMO_MODE is the safety parachute — always replay
    # the canonical fixture configured by env (DEMO_FIXTURE_ID). The
    # request-body `fixture_id` is ignored here on purpose: a live demo
    # must not depend on what the frontend (or a stale browser bundle)
    # happened to send. `fixture_id` stays in the signature to keep the
    # worker contract uniform with run_pipeline().
    demo_id = settings.demo_fixture_id
    try:
        payload = load_demo_fixture(demo_id)
    except FileNotFoundError:
        await _mark_failed(
            session, job_id, variant_set_id,
            "demo_fixture", f"unknown demo fixture: {demo_id}",
        )
        return

    started = time.monotonic()
    for step, delay in _DEMO_STEPS:
        await _update_step(session, job_id, step)
        await asyncio.sleep(delay)

    n = min(n_variants, len(payload.variants.variants))
    trimmed_variants = GeneratorOutput(variants=payload.variants.variants[:n])
    trimmed_structural = payload.structural_results[:n]
    trimmed_difficulty = payload.difficulty_results[:n]
    trimmed_decisions = payload.decisions[:n]

    result = PipelineResult(
        profile=payload.profile,
        variants=trimmed_variants,
        decisions=trimmed_decisions,
        structural_results=trimmed_structural,
        difficulty_results=trimmed_difficulty,
        semantic_result=payload.semantic_result,
        repair_attempts=0,
    )
    elapsed_ms = int((time.monotonic() - started) * 1000)
    await _persist_success(session, variant_set_id, job_id, result, elapsed_ms)


async def run_job(
    *,
    variant_set_id: int,
    job_id: int,
    task_text: str,
    expected_answer: str,
    n_variants: int,
    fixture_id: str,
    request_id: str | None = None,
) -> None:
    """Worker body — runs once per spawned asyncio.Task.

    Errors are logged AND persisted; no exception is re-raised, so the
    asyncio.Task always completes cleanly (its done_callback can run the
    bookkeeping in spawn_job without surprises).
    """
    session_factory = _async_session_factory()
    async with session_factory() as session:
        await _mark_running(session, job_id)
        if get_settings().demo_mode:
            await _run_demo_job(
                session=session,
                variant_set_id=variant_set_id,
                job_id=job_id,
                n_variants=n_variants,
                fixture_id=fixture_id,
            )
            return
        started = time.monotonic()
        try:
            async with _get_llm_semaphore():
                result = await asyncio.wait_for(
                    asyncio.to_thread(
                        run_pipeline,
                        task_text=task_text,
                        expected_answer=expected_answer,
                        n_variants=n_variants,
                        fixture_id=fixture_id,
                        request_id=request_id,
                    ),
                    timeout=WALLCLOCK_SECONDS,
                )
        except asyncio.TimeoutError:
            logger.warning(
                "pipeline timeout job=%s set=%s request_id=%s",
                job_id, variant_set_id, request_id,
            )
            await _mark_failed(
                session, job_id, variant_set_id,
                "timeout", f"pipeline exceeded {WALLCLOCK_SECONDS}s",
            )
            return
        except LLMError as e:
            error_code, error_detail = _classify_llm_error(str(e))
            logger.warning(
                "pipeline LLM error job=%s set=%s request_id=%s code=%s: %s",
                job_id, variant_set_id, request_id, error_code, e,
            )
            await _mark_failed(
                session, job_id, variant_set_id, error_code, error_detail,
            )
            return
        except Exception as e:  # noqa: BLE001 — last-line defense, must persist
            logger.exception(
                "pipeline internal error job=%s set=%s request_id=%s",
                job_id, variant_set_id, request_id,
            )
            await _mark_failed(
                session, job_id, variant_set_id, "internal", repr(e),
            )
            return

        elapsed_ms = int((time.monotonic() - started) * 1000)
        await _persist_success(session, variant_set_id, job_id, result, elapsed_ms)


def spawn_job(app: FastAPI, **kwargs) -> asyncio.Task:
    """Create the asyncio.Task and register it for shutdown bookkeeping.

    The Task is stored in `app.state.background_tasks` so the lifespan
    shutdown handler can await/cancel it; a done_callback removes the
    entry once the task finishes so the dict doesn't grow without bound.

    The dict is initialised by the lifespan; we re-initialise here defensively
    so tests using ASGITransport (which doesn't run lifespan by default) work
    without extra setup.
    """
    if not hasattr(app.state, "background_tasks"):
        app.state.background_tasks = {}
    job_id = kwargs["job_id"]
    task = asyncio.create_task(run_job(**kwargs), name=f"job-{job_id}")
    app.state.background_tasks[job_id] = task
    task.add_done_callback(
        lambda _t, _jid=job_id: app.state.background_tasks.pop(_jid, None)
    )
    return task


# ---------------------------------------------------------------------------
# Regenerate-single (Day 6)
# ---------------------------------------------------------------------------


async def _persist_regenerate_success(
    session: AsyncSession,
    variant_id: int,
    job_id: int,
    result: SingleRegenerateResult,
    elapsed_ms: int,
) -> None:
    """UPDATE the existing Variant row + mark job ok."""
    await session.execute(
        update(Variant)
        .where(Variant.id == variant_id)
        .values(
            content=result.variant.text,
            content_html=None,
            answer=result.variant.answer,
            judge_results_json={
                "structural": result.structural.model_dump(by_alias=True),
                "difficulty": result.difficulty.model_dump(by_alias=True),
                "semantic": result.semantic.model_dump(by_alias=True),
                "decision": result.decision.decision,
                "pass_count": result.decision.pass_count,
                "reasons": result.decision.reasons,
            },
        )
    )
    await session.execute(
        update(GenerationJob)
        .where(GenerationJob.id == job_id)
        .values(status="ok", finished_at=_now(), llm_wallclock_ms=elapsed_ms)
    )
    await session.commit()


async def run_regenerate_job(
    *,
    variant_set_id: int,
    job_id: int,
    variant_id: int,
    target_idx: int,
    task_text: str,
    expected_answer: str,
    fixture_id: str,
    request_id: str | None = None,
) -> None:
    """Worker body for regenerate-single — regenerates one variant in-place."""
    session_factory = _async_session_factory()
    async with session_factory() as session:
        await _mark_running(session, job_id)

        # Load the analyzer profile from the variant set.
        vs_row = (await session.execute(
            select(VariantSet).where(VariantSet.id == variant_set_id)
        )).scalar_one()
        profile = AnalyzerOutput.model_validate(vs_row.analyzed_profile_json)

        # Load all current variants to reconstruct the full set for semantic judge.
        variant_rows = (await session.execute(
            select(Variant)
            .where(Variant.variant_set_id == variant_set_id)
            .order_by(Variant.idx)
        )).scalars().all()
        all_variants = GeneratorOutput(
            variants=[
                GeneratedVariant(idx=v.idx, text=v.content, answer=v.answer or "")
                for v in variant_rows
            ]
        )

        started = time.monotonic()
        try:
            async with _get_llm_semaphore():
                result = await asyncio.wait_for(
                    asyncio.to_thread(
                        run_single_regenerate,
                        task_text=task_text,
                        expected_answer=expected_answer,
                        profile=profile,
                        all_variants=all_variants,
                        target_idx=target_idx,
                        fixture_id=fixture_id,
                        request_id=request_id,
                    ),
                    timeout=WALLCLOCK_SECONDS,
                )
        except asyncio.TimeoutError:
            logger.warning(
                "regenerate timeout job=%s set=%s idx=%s request_id=%s",
                job_id, variant_set_id, target_idx, request_id,
            )
            await _mark_job_failed(
                session, job_id,
                "timeout", f"regenerate exceeded {WALLCLOCK_SECONDS}s",
            )
            return
        except LLMError as e:
            error_code, error_detail = _classify_llm_error(str(e))
            logger.warning(
                "regenerate LLM error job=%s set=%s idx=%s request_id=%s code=%s: %s",
                job_id, variant_set_id, target_idx, request_id, error_code, e,
            )
            await _mark_job_failed(
                session, job_id, error_code, error_detail,
            )
            return
        except Exception as e:  # noqa: BLE001
            logger.exception(
                "regenerate internal error job=%s set=%s idx=%s request_id=%s",
                job_id, variant_set_id, target_idx, request_id,
            )
            await _mark_job_failed(
                session, job_id, "internal", repr(e),
            )
            return

        elapsed_ms = int((time.monotonic() - started) * 1000)
        await _persist_regenerate_success(
            session, variant_id, job_id, result, elapsed_ms
        )


def spawn_regenerate_job(app: FastAPI, **kwargs) -> asyncio.Task:
    """Spawn an asyncio.Task for regenerate-single."""
    if not hasattr(app.state, "background_tasks"):
        app.state.background_tasks = {}
    job_id = kwargs["job_id"]
    task = asyncio.create_task(run_regenerate_job(**kwargs), name=f"regen-{job_id}")
    app.state.background_tasks[job_id] = task
    task.add_done_callback(
        lambda _t, _jid=job_id: app.state.background_tasks.pop(_jid, None)
    )
    return task
