"""Unit tests for the async job_runner — DB persistence, failure modes.

Day 4 PR #18. We monkeypatch `apps.api.pipeline.job_runner.run_pipeline`
to isolate this layer from the real pipeline (which itself is covered by
test_orchestrator.py). Three cases:

  - happy path: success → variants in DB, set 'ok', job 'ok' with elapsed_ms.
  - LLMError: job 'failed' with error_code='llm_error', set 'failed'.
  - asyncio.TimeoutError: job 'failed' with error_code='timeout' — driven
    by monkeypatching WALLCLOCK_SECONDS to a tiny value and making the
    fake pipeline sleep longer.

aiosqlite + Base.metadata.create_all gives us the full schema cheaply.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    async_sessionmaker,
    create_async_engine,
)

from apps.api.db.models import (
    Base,
    GenerationJob,
    Task,
    User,
    Variant,
    VariantSet,
)
from apps.api.llm.base import LLMError
from apps.api.pipeline import job_runner
from apps.api.pipeline.orchestrator import PipelineResult
from apps.api.pipeline.orchestrator import SingleRegenerateResult
from apps.api.pipeline.schemas import (
    AnalyzerOutput,
    DifficultyJudgeOutput,
    GeneratedVariant,
    GeneratorOutput,
    SemanticJudgeOutput,
    StructuralJudgeOutput,
    VotingDecision,
)


# --- fixtures -------------------------------------------------------------

@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    eng = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest.fixture
async def seeded(engine: AsyncEngine) -> tuple[async_sessionmaker, int, int]:
    """Seed a user/task/variant_set/job and return (factory, set_id, job_id)."""
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as s:
        user = User(email="t@example.com", password_hash="x")
        s.add(user)
        await s.flush()
        task = Task(
            user_id=user.id, title="t", subject="math",
            source_type="text", original_text="seed",
        )
        s.add(task)
        await s.flush()
        vs = VariantSet(
            task_id=task.id, n_variants=3,
            params_json={}, policy_name="default", policy_version="0.1",
            prompt_versions_json={}, status="pending",
        )
        s.add(vs)
        await s.flush()
        job = GenerationJob(variant_set_id=vs.id, status="queued")
        s.add(job)
        await s.commit()
        return factory, vs.id, job.id


@pytest.fixture(autouse=True)
def _override_session_factory(monkeypatch: pytest.MonkeyPatch, engine: AsyncEngine) -> None:
    """Force job_runner._async_session_factory to use the test engine."""
    factory = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(
        job_runner, "_async_session_factory", lambda: factory
    )


# --- helpers --------------------------------------------------------------

def _fake_pipeline_result(n: int) -> PipelineResult:
    """Build a PipelineResult with N variants all 'keep'."""
    profile = AnalyzerOutput(
        subject="math",
        steps=2,
        operations=["multiplication", "division"],
        bloom_level="apply",
        lexical_complexity="A2",
        answer_form="число",
        invariants=["формат: найти a/b от c"],
        numeric_range_class="int_0_100",
        solution_uniqueness="unique",
    )
    variants = GeneratorOutput(
        variants=[
            {"idx": i, "text": f"variant {i}", "answer": str(i * 10 + 1)}
            for i in range(n)
        ]
    )
    structural = [
        StructuralJudgeOutput(
            **{"pass": True}, missing_invariants=[], extras=[],
            score=10, reasoning="ok",
        )
        for _ in range(n)
    ]
    difficulty = [
        DifficultyJudgeOutput(
            delta_estimate=0, **{"pass": True}, score=10, reasoning="ok",
        )
        for _ in range(n)
    ]
    semantic = SemanticJudgeOutput(
        duplicate_pairs=[], answer_collisions=[], trivial_copies=[],
        **{"pass": True}, score=10, reasoning="ok",
    )
    decisions = [
        VotingDecision(variant_idx=i, decision="keep", pass_count=3, reasons=[])
        for i in range(n)
    ]
    return PipelineResult(
        profile=profile,
        variants=variants,
        decisions=decisions,
        structural_results=structural,
        difficulty_results=difficulty,
        semantic_result=semantic,
        repair_attempts=0,
    )


# --- tests ----------------------------------------------------------------

@pytest.mark.fast
async def test_run_job_happy_path_persists_variants(
    seeded: tuple[async_sessionmaker, int, int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    factory, vs_id, job_id = seeded

    def fake_pipeline(**kwargs) -> PipelineResult:
        return _fake_pipeline_result(3)

    monkeypatch.setattr(job_runner, "run_pipeline", fake_pipeline)

    await job_runner.run_job(
        variant_set_id=vs_id, job_id=job_id,
        task_text="x", expected_answer="", n_variants=3,
        fixture_id="m01", request_id="req-1",
    )

    async with factory() as s:
        job = await s.get(GenerationJob, job_id)
        assert job.status == "ok"
        assert job.started_at is not None
        assert job.finished_at is not None

        vs = await s.get(VariantSet, vs_id)
        assert vs.status == "ok"
        assert vs.analyzed_profile_json is not None
        assert vs.analyzed_profile_json["bloom_level"] == "apply"

        rows = (await s.execute(
            select(Variant).where(Variant.variant_set_id == vs_id).order_by(Variant.idx)
        )).scalars().all()
        assert len(rows) == 3
        assert [r.idx for r in rows] == [0, 1, 2]
        assert rows[0].judge_results_json["decision"] == "keep"


@pytest.mark.fast
async def test_run_job_llm_error_marks_failed(
    seeded: tuple[async_sessionmaker, int, int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    factory, vs_id, job_id = seeded

    def fake_pipeline(**kwargs) -> PipelineResult:
        raise LLMError("gigachat 429")

    monkeypatch.setattr(job_runner, "run_pipeline", fake_pipeline)

    await job_runner.run_job(
        variant_set_id=vs_id, job_id=job_id,
        task_text="x", expected_answer="", n_variants=3,
        fixture_id="m01", request_id="req-2",
    )

    async with factory() as s:
        job = await s.get(GenerationJob, job_id)
        assert job.status == "failed"
        assert job.error_code == "llm_error"
        assert "429" in job.error_detail

        vs = await s.get(VariantSet, vs_id)
        assert vs.status == "failed"

        rows = (await s.execute(
            select(Variant).where(Variant.variant_set_id == vs_id)
        )).scalars().all()
        assert rows == []


@pytest.mark.fast
@pytest.mark.parametrize(
    "raised_message,scenario_id",
    [
        # Top-level fake/recorded LLM client (apps/api/llm/fake_client.py:92).
        pytest.param(
            "Fixture missing for backend=fake prompt=analyzer "
            "fixture=user-99999 (looked at /tmp/fake.json)",
            "fake_client_top_level",
            id="fake_client_top_level",
        ),
        # Per-step Analyzer fixture (apps/api/pipeline/analyzer.py:75).
        # This is the REAL message a teacher saw on `LLM_BACKEND=fake` +
        # `fixture_id=user-2` (live S2 smoke 2026-05-21). Without the
        # " fixture missing:" marker it leaked technical paths to the UI.
        pytest.param(
            "Analyzer fixture missing: "
            "/Users/vadim/teacherflow/apps/api/prompts/fixtures/analyzer/"
            "user-2.json. Available fixtures: ['m01']",
            "analyzer_per_step",
            id="analyzer_per_step",
        ),
        # Per-step Generator fixture (apps/api/pipeline/generator.py:98).
        pytest.param(
            "Generator fixture missing: /…/generator/user-2.json. "
            "Available fixtures: ['m01']",
            "generator_per_step",
            id="generator_per_step",
        ),
        # Per-step DifficultyJudge fixture (apps/api/pipeline/judges/difficulty.py:82).
        pytest.param(
            "DifficultyJudge fixture missing: /…/judges/difficulty/user-2.json. "
            "Available fixtures: ['m01']",
            "difficulty_judge_per_step",
            id="difficulty_judge_per_step",
        ),
    ],
)
async def test_run_job_missing_cassette_surfaces_actionable_error(
    seeded: tuple[async_sessionmaker, int, int],
    monkeypatch: pytest.MonkeyPatch,
    raised_message: str,
    scenario_id: str,
) -> None:
    """P0-1 (2026-05-21): when LLM_BACKEND=fake|recorded and the user-supplied
    fixture_id has no cassette/JSON, error_code must be 'missing_cassette'
    and error_detail must mention the actionable hint (gigachat or DEMO_MODE).

    Covers BOTH the top-level fake-client message (one shape) and the
    per-step analyzer/generator/judge messages (other shape, originally
    missed by the classifier — caught by live S2 smoke against Postgres).
    """
    factory, vs_id, job_id = seeded

    def fake_pipeline(**kwargs) -> PipelineResult:
        raise LLMError(raised_message)

    monkeypatch.setattr(job_runner, "run_pipeline", fake_pipeline)

    await job_runner.run_job(
        variant_set_id=vs_id, job_id=job_id,
        task_text="реши уравнение 2x+5=15", expected_answer="x=5",
        n_variants=3, fixture_id="user-99999", request_id=f"req-{scenario_id}",
    )

    async with factory() as s:
        job = await s.get(GenerationJob, job_id)
        assert job.status == "failed"
        assert job.error_code == "missing_cassette", (
            f"scenario={scenario_id} expected missing_cassette, got "
            f"{job.error_code} for message {raised_message!r}"
        )
        # User-friendly message — no raw paths, no backend internals.
        assert "DEMO_MODE" in job.error_detail
        assert "gigachat" in job.error_detail
        # And the technical leak is gone — no absolute paths, no list of
        # available fixtures, no internal class name.
        assert "/tmp/fake.json" not in job.error_detail
        assert "Available fixtures" not in job.error_detail
        assert ".json" not in job.error_detail

        vs = await s.get(VariantSet, vs_id)
        assert vs.status == "failed"


@pytest.mark.fast
async def test_run_job_timeout_marks_failed(
    seeded: tuple[async_sessionmaker, int, int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    factory, vs_id, job_id = seeded

    # Shrink the budget so the test takes ~50ms, not 60s.
    monkeypatch.setattr(job_runner, "WALLCLOCK_SECONDS", 0.05)

    def slow_pipeline(**kwargs) -> PipelineResult:
        time.sleep(0.5)  # blocks the worker thread past the budget
        return _fake_pipeline_result(3)

    monkeypatch.setattr(job_runner, "run_pipeline", slow_pipeline)

    await job_runner.run_job(
        variant_set_id=vs_id, job_id=job_id,
        task_text="x", expected_answer="", n_variants=3,
        fixture_id="m01", request_id="req-3",
    )

    async with factory() as s:
        job = await s.get(GenerationJob, job_id)
        assert job.status == "failed"
        assert job.error_code == "timeout"

        vs = await s.get(VariantSet, vs_id)
        assert vs.status == "failed"


@pytest.mark.fast
async def test_run_job_partial_when_needs_review(
    seeded: tuple[async_sessionmaker, int, int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If orchestrator emits needs_review (repair exhausted), set=partial."""
    factory, vs_id, job_id = seeded
    result = _fake_pipeline_result(3)
    # Flip one to needs_review to exercise the 'partial' branch.
    result.decisions[1] = VotingDecision(
        variant_idx=1, decision="needs_review", pass_count=1,
        reasons=["structural: missing invariant"],
    )

    monkeypatch.setattr(job_runner, "run_pipeline", lambda **_: result)

    await job_runner.run_job(
        variant_set_id=vs_id, job_id=job_id,
        task_text="x", expected_answer="", n_variants=3,
        fixture_id="m01",
    )

    async with factory() as s:
        vs = await s.get(VariantSet, vs_id)
        assert vs.status == "partial"
        job = await s.get(GenerationJob, job_id)
        assert job.status == "ok"  # job ran fine — only set quality differs


# --- run_regenerate_job (Day 6) ---------------------------------------------

@pytest.fixture
async def seeded_with_variants(engine: AsyncEngine) -> tuple[async_sessionmaker, int, int, int, int]:
    """Seed user/task/variant_set + 3 variants + fresh job; return (factory, set_id, job_id, variant0_id, task_id)."""
    factory = async_sessionmaker(engine, expire_on_commit=False)
    profile = AnalyzerOutput(
        subject="math",
        steps=2,
        operations=["multiplication", "division"],
        bloom_level="apply",
        lexical_complexity="A2",
        answer_form="число",
        invariants=["формат: найти a/b от c"],
        numeric_range_class="int_0_100",
        solution_uniqueness="unique",
    )
    async with factory() as s:
        user = User(email="t@example.com", password_hash="x")
        s.add(user)
        await s.flush()
        task = Task(
            user_id=user.id, title="t", subject="math",
            source_type="text", original_text="Найдите 3/4 от числа 60.",
        )
        s.add(task)
        await s.flush()
        vs = VariantSet(
            task_id=task.id, n_variants=3,
            params_json={"fixture_id": "m01", "expected_answer": "45"},
            policy_name="default", policy_version="0.1",
            prompt_versions_json={}, status="ok",
            analyzed_profile_json=profile.model_dump(),
        )
        s.add(vs)
        await s.flush()
        variant_ids = []
        for i in range(3):
            v = Variant(
                variant_set_id=vs.id, idx=i,
                content=f"variant {i}", answer=str(i * 10 + 1),
                judge_results_json={"decision": "keep", "pass_count": 3, "reasons": []},
            )
            s.add(v)
            await s.flush()
            variant_ids.append(v.id)
        job = GenerationJob(variant_set_id=vs.id, status="queued", step="regenerate")
        s.add(job)
        await s.commit()
        return factory, vs.id, job.id, variant_ids[0], task.id


@pytest.mark.fast
async def test_run_regenerate_job_updates_variant(
    seeded_with_variants: tuple[async_sessionmaker, int, int, int, int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Regenerate-single updates the existing Variant row and marks job ok."""
    factory, vs_id, job_id, v0_id, _task_id = seeded_with_variants

    regen_result = SingleRegenerateResult(
        variant=GeneratedVariant(idx=0, text="regenerated text", answer="99"),
        structural=StructuralJudgeOutput(
            **{"pass": True}, missing_invariants=[], extras=[],
            score=10, reasoning="ok",
        ),
        difficulty=DifficultyJudgeOutput(
            delta_estimate=0, **{"pass": True}, score=10, reasoning="ok",
        ),
        semantic=SemanticJudgeOutput(
            duplicate_pairs=[], answer_collisions=[], trivial_copies=[],
            **{"pass": True}, score=10, reasoning="ok",
        ),
        decision=VotingDecision(variant_idx=0, decision="keep", pass_count=3, reasons=[]),
    )

    monkeypatch.setattr(
        job_runner, "run_single_regenerate", lambda **_: regen_result
    )

    await job_runner.run_regenerate_job(
        variant_set_id=vs_id, job_id=job_id,
        variant_id=v0_id, target_idx=0,
        task_text="x", expected_answer="45",
        fixture_id="m01", request_id="regen-1",
    )

    async with factory() as s:
        job = await s.get(GenerationJob, job_id)
        assert job.status == "ok"
        assert job.finished_at is not None

        v = await s.get(Variant, v0_id)
        assert v.content == "regenerated text"
        assert v.answer == "99"
        assert v.judge_results_json["decision"] == "keep"

        # Other variants unchanged.
        rows = (await s.execute(
            select(Variant).where(Variant.variant_set_id == vs_id).order_by(Variant.idx)
        )).scalars().all()
        assert len(rows) == 3
        assert rows[1].content == "variant 1"
        assert rows[2].content == "variant 2"


@pytest.mark.fast
async def test_run_regenerate_job_failure_does_not_change_set_status(
    seeded_with_variants: tuple[async_sessionmaker, int, int, int, int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If regenerate fails, only the job is marked failed — the variant set stays ok."""
    factory, vs_id, job_id, v0_id, _task_id = seeded_with_variants

    def fail_regen(**_):
        raise LLMError("gigachat 500")

    monkeypatch.setattr(job_runner, "run_single_regenerate", fail_regen)

    await job_runner.run_regenerate_job(
        variant_set_id=vs_id, job_id=job_id,
        variant_id=v0_id, target_idx=0,
        task_text="x", expected_answer="45",
        fixture_id="m01",
    )

    async with factory() as s:
        job = await s.get(GenerationJob, job_id)
        assert job.status == "failed"
        assert job.error_code == "llm_error"

        vs = await s.get(VariantSet, vs_id)
        assert vs.status == "ok"  # set untouched

        v = await s.get(Variant, v0_id)
        assert v.content == "variant 0"  # variant untouched


# ---------------------------------------------------------------------------
# DEMO_MODE parachute (P0-2)
# ---------------------------------------------------------------------------


@pytest.mark.fast
async def test_run_demo_job_always_uses_settings_demo_fixture_id(
    seeded: tuple[async_sessionmaker, int, int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """P0-2 (2026-05-21): DEMO_MODE must replay settings.demo_fixture_id
    regardless of the fixture_id in the request body. Before the fix, a
    request with fixture_id='m01' or 'e01' would override the env-pinned
    canonical fixture — fragile for live demos where env is the source of
    truth.

    We monkeypatch get_settings() to return demo_mode=True with a known
    demo_fixture_id, capture the argument that load_demo_fixture is
    called with, and assert it matches the env value, NOT the request
    body's fixture_id.
    """
    factory, vs_id, job_id = seeded

    class _StubSettings:
        demo_mode = True
        demo_fixture_id = "m01"
        llm_concurrency = 8
        pipeline_wallclock_seconds = 60.0

    monkeypatch.setattr(job_runner, "get_settings", lambda: _StubSettings())
    monkeypatch.setattr(job_runner, "_DEMO_STEPS", [])  # don't sleep in tests

    captured: dict[str, str] = {}

    def fake_load(demo_id: str):
        captured["demo_id"] = demo_id
        # Reuse the real m01 payload — we only assert the id, not the
        # contents (those are covered by test_demo_fixtures.py).
        from apps.api.demo.fixtures import load_demo_fixture
        return load_demo_fixture("m01")

    monkeypatch.setattr(job_runner, "load_demo_fixture", fake_load)

    # Request body asks for "user-99999" — the parachute must IGNORE it.
    await job_runner.run_job(
        variant_set_id=vs_id, job_id=job_id,
        task_text="x", expected_answer="", n_variants=3,
        fixture_id="user-99999", request_id="req-demo",
    )

    assert captured["demo_id"] == "m01", (
        f"DEMO_MODE must use settings.demo_fixture_id, got {captured.get('demo_id')!r}"
    )

    async with factory() as s:
        job = await s.get(GenerationJob, job_id)
        assert job.status == "ok", f"demo job should succeed, got {job.status}"

        vs = await s.get(VariantSet, vs_id)
        assert vs.status in ("ok", "partial")


@pytest.mark.fast
async def test_run_demo_job_ignores_m01_in_request_body(
    seeded: tuple[async_sessionmaker, int, int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Regression guard for the specific case the old code allowed:
    when fixture_id is 'm01' or 'e01', the demo path must STILL use
    settings.demo_fixture_id, not the request value. This protects
    against a stale frontend bundle that still sends 'm01'/'e01' from
    overriding the operator's env-pinned canonical demo.
    """
    factory, vs_id, job_id = seeded

    class _StubSettings:
        demo_mode = True
        demo_fixture_id = "e01"  # operator pinned to e01 in env
        llm_concurrency = 8
        pipeline_wallclock_seconds = 60.0

    monkeypatch.setattr(job_runner, "get_settings", lambda: _StubSettings())
    monkeypatch.setattr(job_runner, "_DEMO_STEPS", [])  # don't sleep in tests

    captured: dict[str, str] = {}

    def fake_load(demo_id: str):
        captured["demo_id"] = demo_id
        from apps.api.demo.fixtures import load_demo_fixture
        return load_demo_fixture("e01")

    monkeypatch.setattr(job_runner, "load_demo_fixture", fake_load)

    # Request body shouts "m01" — old behaviour would honour it; new
    # behaviour must still use the env-pinned "e01".
    await job_runner.run_job(
        variant_set_id=vs_id, job_id=job_id,
        task_text="x", expected_answer="", n_variants=3,
        fixture_id="m01", request_id="req-demo-clash",
    )

    assert captured["demo_id"] == "e01", (
        f"DEMO_MODE must use settings.demo_fixture_id even when request "
        f"body sends a known goldset id; got {captured.get('demo_id')!r}"
    )
