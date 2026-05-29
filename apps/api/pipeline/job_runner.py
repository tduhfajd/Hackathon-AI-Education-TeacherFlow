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
from collections.abc import Callable
from datetime import datetime, timezone

from fastapi import FastAPI
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.config import get_settings
from apps.api.db.models import GenerationJob, Task, Variant, VariantSet
from apps.api.policies import resolve_policy_for_subject
from apps.api.db.session import _async_session_factory
from apps.api.llm.base import LLMError
from apps.api.pipeline.variation_types import normalize_variation_types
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
    VariantProfileSnapshot,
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


async def recover_interrupted_jobs() -> int:
    """Mark orphaned running jobs as failed after worker restart.

    Background jobs run in-memory as asyncio tasks. If the API process
    restarts (deploy/crash), in-flight tasks disappear but DB rows may
    remain in ``running`` forever. On startup we convert those rows to a
    terminal state so polling clients can retry instead of hanging.
    """
    session_factory = _async_session_factory()
    async with session_factory() as session:
        interrupted = (
            await session.execute(
                select(GenerationJob.id, GenerationJob.variant_set_id).where(
                    GenerationJob.status == "running"
                )
            )
        ).all()
        if not interrupted:
            return 0

        job_ids = [row.id for row in interrupted]
        variant_set_ids = [row.variant_set_id for row in interrupted]
        await session.execute(
            update(GenerationJob)
            .where(GenerationJob.id.in_(job_ids), GenerationJob.status == "running")
            .values(
                status="failed",
                error_code="worker_restarted",
                error_detail=(
                    "Generation interrupted by API restart. "
                    "Please retry generation."
                ),
                finished_at=_now(),
            )
        )
        await session.execute(
            update(VariantSet)
            .where(VariantSet.id.in_(variant_set_ids), VariantSet.status == "pending")
            .values(status="failed")
        )
        await session.commit()

    logger.warning(
        "Recovered %d interrupted running generation job(s) after startup",
        len(job_ids),
    )
    return len(job_ids)


async def _mark_running(session: AsyncSession, job_id: int) -> None:
    await session.execute(
        update(GenerationJob)
        .where(GenerationJob.id == job_id)
        .values(status="running", started_at=_now(), step="analyze")
    )
    await session.commit()


async def _mark_step(job_id: int, step: str) -> None:
    """Persist pipeline phase for polling / SSE (own session — safe from worker thread)."""
    factory = _async_session_factory()
    async with factory() as session:
        await session.execute(
            update(GenerationJob)
            .where(GenerationJob.id == job_id)
            .values(step=step)
        )
        await session.commit()


def _make_step_callback(job_id: int) -> Callable[[str], None]:
    """Thread-safe hook: orchestrator runs in asyncio.to_thread."""
    loop = asyncio.get_running_loop()

    def on_step(step: str) -> None:
        asyncio.run_coroutine_threadsafe(_mark_step(job_id, step), loop)

    return on_step


def _make_draft_callback(
    variant_set_id: int,
    job_id: int,
) -> Callable[[GeneratorOutput, AnalyzerOutput], None]:
    """Persist generated variants before judges so the UI can show drafts."""
    loop = asyncio.get_running_loop()

    def on_variants_draft(variants: GeneratorOutput, profile: AnalyzerOutput) -> None:
        asyncio.run_coroutine_threadsafe(
            _persist_draft_variants(variant_set_id, job_id, profile, variants),
            loop,
        )

    return on_variants_draft


async def _persist_draft_variants(
    variant_set_id: int,
    job_id: int,
    profile: AnalyzerOutput,
    variants: GeneratorOutput,
) -> None:
    """Write draft variant rows; set stays ``pending`` until final persist."""
    factory = _async_session_factory()
    async with factory() as session:
        await session.execute(
            delete(Variant).where(Variant.variant_set_id == variant_set_id)
        )
        await session.execute(
            update(VariantSet)
            .where(VariantSet.id == variant_set_id)
            .values(analyzed_profile_json=profile.model_dump())
        )
        draft_payload = {"draft": True, "decision": "pending"}
        for v in variants.variants:
            session.add(
                Variant(
                    variant_set_id=variant_set_id,
                    idx=v.idx,
                    content=v.text,
                    answer=v.answer,
                    judge_results_json=draft_payload,
                )
            )
        await session.execute(
            update(GenerationJob)
            .where(GenerationJob.id == job_id)
            .values(step="variants_draft")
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


def _record_job_failure_metrics(
    task_row: Task,
    request_id: str | None,
    error_code: str,
) -> None:
    from apps.api.observability.subject_metrics import (
        build_generation_context,
        record_generation_failed,
    )
    from apps.api.policies import resolve_policy_for_subject

    policy = resolve_policy_for_subject(task_row.subject, course_slug=task_row.course_slug)
    ctx = build_generation_context(
        subject_slug=task_row.subject,
        grade_level=task_row.grade_level,
        course_slug=task_row.course_slug,
        method_family=None,
        policy_name=policy.policy_name,
        policy_version=policy.policy_version,
        request_id=request_id,
    )
    record_generation_failed(ctx, error_code=error_code)


def _profile_axes_payload(vp: AnalyzerOutput | VariantProfileSnapshot) -> dict[str, object]:
    """Compact per-variant difficulty axes for Equivalence Proof UI (JSONB, no migration)."""
    return {
        "steps": vp.steps,
        "operations": vp.operations,
        "bloom_level": vp.bloom_level,
        "lexical_complexity": vp.lexical_complexity,
        "answer_form": vp.answer_form,
        "numeric_range_class": vp.numeric_range_class,
        "cefr_level": vp.cefr_level,
        "grammar_targets": vp.grammar_targets,
    }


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
            "Переключите LLM_BACKEND=gigachat для живой генерации.",
        )
    return "llm_error", message


async def _persist_success(
    session: AsyncSession,
    variant_set_id: int,
    job_id: int,
    result: PipelineResult,
    elapsed_ms: int,
    *,
    user_id: int,
    task_id: int,
) -> None:
    """Write profile + variants + verdicts; mark job ok and set set.status.

    set.status = 'ok' if every variant's decision ∈ {keep, warn};
    'partial' if any are needs_review (which is what the orchestrator
    emits when repair retries are exhausted).
    """
    all_accepted = all(d.decision in ("keep", "warn") for d in result.decisions)
    set_status = "ok" if all_accepted else "partial"
    policy = resolve_policy_for_subject(
        result.profile.subject,
        course_slug=result.profile.course_slug,
        method_family=result.profile.method_family,
    )
    from apps.api.observability.subject_metrics import (
        build_generation_context,
        record_generation_completed,
    )

    await session.execute(
        update(VariantSet)
        .where(VariantSet.id == variant_set_id)
        .values(
            analyzed_profile_json=result.profile.model_dump(),
            policy_name=policy.policy_name,
            policy_version=policy.policy_version,
            status=set_status,
        )
    )

    await session.execute(
        delete(Variant).where(Variant.variant_set_id == variant_set_id)
    )

    # Per-variant rows with the full judge verdict bundle. Set-level
    # semantic verdict is included on every variant for easier UI
    # rendering (avoids a JOIN to a hypothetical set-level table) — it's
    # tiny (a couple of fields) so the duplication cost is negligible.
    sources = result.judge_sources
    for v in result.variants.variants:
        decision = result.decisions[v.idx]
        judge_payload: dict = {
            "structural": result.structural_results[v.idx].model_dump(by_alias=True),
            "difficulty": result.difficulty_results[v.idx].model_dump(by_alias=True),
            "semantic": result.semantic_result.model_dump(by_alias=True),
            "decision": decision.decision,
            "pass_count": decision.pass_count,
            "reasons": decision.reasons,
        }
        if sources is not None:
            judge_payload["judge_sources"] = sources.for_variant(v.idx)
        vp = result.variant_profiles.get(v.idx)
        if vp is not None:
            judge_payload["profile"] = _profile_axes_payload(vp)
        variant_row = Variant(
            variant_set_id=variant_set_id,
            idx=v.idx,
            content=v.text,
            answer=v.answer,
            judge_results_json=judge_payload,
        )
        session.add(variant_row)

    await session.execute(
        update(GenerationJob)
        .where(GenerationJob.id == job_id)
        .values(
            status="ok",
            finished_at=_now(),
            llm_wallclock_ms=elapsed_ms,
            llm_calls_total=result.llm_calls_total,
            llm_calls_skipped=result.llm_calls_skipped,
            llm_tokens_total=result.llm_tokens_total,
        )
    )
    from apps.api.db.events import record_modification_event

    keep_count = sum(1 for d in result.decisions if d.decision in ("keep", "warn"))
    keep_rate = round(keep_count / max(len(result.decisions), 1), 3)
    judge_disagreements = sum(1 for d in result.decisions if d.pass_count < 3)
    record_generation_completed(
        build_generation_context(
            subject_slug=result.profile.subject,
            grade_level=result.profile.grade_level,
            course_slug=result.profile.course_slug,
            method_family=result.profile.method_family,
            policy_name=policy.policy_name,
            policy_version=policy.policy_version,
            request_id=None,
        ),
        set_status=set_status,
        keep_rate=keep_rate,
        repair_attempts=result.repair_attempts,
        judge_disagreements=judge_disagreements,
    )
    await record_modification_event(
        session,
        user_id=user_id,
        event_type="generation_completed",
        task_id=task_id,
        variant_set_id=variant_set_id,
        detail={
            "status": set_status,
            "n_variants": len(result.variants.variants),
            "keep_rate": keep_rate,
            "subject_slug": result.profile.subject,
            "method_family": result.profile.method_family,
            "policy_name": policy.policy_name,
            "policy_version": policy.policy_version,
            "llm_calls_total": result.llm_calls_total,
            "llm_tokens_total": result.llm_tokens_total,
        },
    )
    await session.commit()


async def run_job(
    *,
    variant_set_id: int,
    job_id: int,
    task_id: int,
    user_id: int,
    task_text: str,
    expected_answer: str,
    n_variants: int,
    fixture_id: str,
    request_id: str | None = None,
    cached_profile: dict | None = None,
    quality_mode: str = "full",
) -> None:
    """Worker body — runs once per spawned asyncio.Task.

    Errors are logged AND persisted; no exception is re-raised, so the
    asyncio.Task always completes cleanly (its done_callback can run the
    bookkeeping in spawn_job without surprises).
    """
    session_factory = _async_session_factory()
    async with session_factory() as session:
        await _mark_running(session, job_id)
        task_row = (await session.execute(
            select(Task).where(Task.id == task_id)
        )).scalar_one()
        vs_row = (await session.execute(
            select(VariantSet).where(VariantSet.id == variant_set_id)
        )).scalar_one()
        params = vs_row.params_json or {}
        variation_types = normalize_variation_types(params.get("variation_types"))
        require_unique_answers = bool(params.get("require_unique_answers", True))
        locked_fragments = params.get("locked_fragments") or []
        number_range = params.get("number_range")
        on_step = _make_step_callback(job_id)
        on_variants_draft = _make_draft_callback(variant_set_id, job_id)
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
                        variation_types=variation_types,
                        locked_fragments=locked_fragments,
                        number_range=number_range,
                        require_unique_answers=require_unique_answers,
                        cached_profile=cached_profile,
                        task_subject=task_row.subject,
                        grade_level=task_row.grade_level,
                        course_slug=task_row.course_slug,
                        quality_mode=quality_mode,  # type: ignore[arg-type]
                        on_step=on_step,
                        on_variants_draft=on_variants_draft,
                    ),
                    timeout=WALLCLOCK_SECONDS,
                )
        except asyncio.TimeoutError:
            logger.warning(
                "pipeline timeout job=%s set=%s request_id=%s subject=%s grade=%s",
                job_id,
                variant_set_id,
                request_id,
                task_row.subject,
                task_row.grade_level,
            )
            _record_job_failure_metrics(task_row, request_id, "timeout")
            await _mark_failed(
                session, job_id, variant_set_id,
                "timeout", f"pipeline exceeded {WALLCLOCK_SECONDS}s",
            )
            return
        except LLMError as e:
            error_code, error_detail = _classify_llm_error(str(e))
            logger.warning(
                "pipeline LLM error job=%s set=%s request_id=%s subject=%s code=%s: %s",
                job_id,
                variant_set_id,
                request_id,
                task_row.subject,
                error_code,
                e,
            )
            _record_job_failure_metrics(task_row, request_id, error_code)
            await _mark_failed(
                session, job_id, variant_set_id, error_code, error_detail,
            )
            return
        except Exception as e:  # noqa: BLE001 — last-line defense, must persist
            logger.exception(
                "pipeline internal error job=%s set=%s request_id=%s subject=%s",
                job_id,
                variant_set_id,
                request_id,
                task_row.subject,
            )
            _record_job_failure_metrics(task_row, request_id, "internal")
            await _mark_failed(
                session, job_id, variant_set_id, "internal", repr(e),
            )
            return

        elapsed_ms = int((time.monotonic() - started) * 1000)
        if not result.analyze_cache_hit:
            await session.execute(
                update(Task)
                .where(Task.id == task_id)
                .values(analyzed_json=result.profile.model_dump())
            )
        await _mark_step(job_id, "save")
        await _persist_success(
            session,
            variant_set_id,
            job_id,
            result,
            elapsed_ms,
            user_id=user_id,
            task_id=task_id,
        )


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
    *,
    llm_calls_total: int,
    llm_calls_skipped: int,
    llm_tokens_total: int,
) -> None:
    """UPDATE the existing Variant row + mark job ok."""
    judge_payload: dict = {
        "structural": result.structural.model_dump(by_alias=True),
        "difficulty": result.difficulty.model_dump(by_alias=True),
        "semantic": result.semantic.model_dump(by_alias=True),
        "decision": result.decision.decision,
        "pass_count": result.decision.pass_count,
        "reasons": result.decision.reasons,
    }
    if result.variant.profile is not None:
        judge_payload["profile"] = result.variant.profile.model_dump(by_alias=True)
    await session.execute(
        update(Variant)
        .where(Variant.id == variant_id)
        .values(
            content=result.variant.text,
            content_html=None,
            answer=result.variant.answer,
            judge_results_json=judge_payload,
        )
    )
    await session.execute(
        update(GenerationJob)
        .where(GenerationJob.id == job_id)
        .values(
            status="ok",
            finished_at=_now(),
            llm_wallclock_ms=elapsed_ms,
            llm_calls_total=llm_calls_total,
            llm_calls_skipped=llm_calls_skipped,
            llm_tokens_total=llm_tokens_total,
        )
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

        regen_params = vs_row.params_json or {}
        on_step = _make_step_callback(job_id)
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
                        variation_types=normalize_variation_types(
                            regen_params.get("variation_types")
                        ),
                        locked_fragments=regen_params.get("locked_fragments") or [],
                        number_range=regen_params.get("number_range"),
                        on_step=on_step,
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
        from apps.api.llm.metrics import get_llm_metrics

        metrics = get_llm_metrics()
        await _persist_regenerate_success(
            session,
            variant_id,
            job_id,
            result,
            elapsed_ms,
            llm_calls_total=metrics.calls_total,
            llm_calls_skipped=metrics.calls_skipped,
            llm_tokens_total=metrics.tokens_total,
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
