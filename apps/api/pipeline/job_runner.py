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
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.db.models import GenerationJob, Variant, VariantSet
from apps.api.db.session import _async_session_factory
from apps.api.llm.base import LLMError
from apps.api.pipeline.orchestrator import PipelineResult, run_pipeline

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
LLM_CONCURRENCY = 8


def _get_llm_semaphore() -> asyncio.Semaphore:
    loop = asyncio.get_running_loop()
    sem = _LLM_SEMAPHORES.get(id(loop))
    if sem is None:
        sem = asyncio.Semaphore(LLM_CONCURRENCY)
        _LLM_SEMAPHORES[id(loop)] = sem
    return sem


# CLAUDE.md §5 — per-request wall-clock budget. Module-level so tests can
# monkeypatch it to a small value (e.g. 0.05s) for the timeout-path test.
WALLCLOCK_SECONDS: float = 60.0


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def _mark_running(session: AsyncSession, job_id: int) -> None:
    await session.execute(
        update(GenerationJob)
        .where(GenerationJob.id == job_id)
        .values(status="running", started_at=_now())
    )
    await session.commit()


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
            logger.warning(
                "pipeline LLM error job=%s set=%s request_id=%s: %s",
                job_id, variant_set_id, request_id, e,
            )
            await _mark_failed(
                session, job_id, variant_set_id, "llm_error", str(e),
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
