"""Variants routes — POST /variant_sets (idempotent, 202), GET /variant_sets/{id}.

Day 4 PR #18. POST kicks off a fire-and-forget asyncio.Task that runs the
full pipeline; the response returns immediately with job + set ids so the
UI can poll `GET /generation_jobs/{id}`. GET returns the composite
EvaluationView payload: profile + variants + per-variant verdicts +
latest-job status.

Idempotency: see `pipeline/idempotency.py`. The race between two parallel
POSTs is handled by a UNIQUE(idempotency_key) constraint + try/except
IntegrityError → re-select pattern.
"""

from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from apps.api.auth.dependencies import get_current_user
from apps.api.db.models import GenerationJob, User, Variant, VariantSet
from apps.api.db.session import get_session
from apps.api.ratelimit import enforce_generate_limit
from apps.api.policies import resolve_policy_for_subject
from apps.api.pipeline.idempotency import compute_idempotency_key
from apps.api.db.events import record_modification_event
from apps.api.pipeline.generation_params import (
    normalize_locked_fragments,
    normalize_number_range,
)
from apps.api.pipeline.variation_types import (
    VALID_VARIATION_TYPES,
    VariationType,
    normalize_variation_types,
)
from apps.api.pipeline.job_runner import spawn_job, spawn_regenerate_job
from apps.api.pipeline.refine import refine_variant_text
from apps.api.routes.tasks import load_owned_task
from apps.api.llm.base import LLMError
from apps.api.exports.html_sanitize import html_to_plain_text, sanitize_html

router = APIRouter(prefix="/variant_sets", tags=["variants"])


# --- Schemas ---------------------------------------------------------------

class NumberRangeParams(BaseModel):
    min: float | None = None
    max: float | None = None
    kind: Literal["int", "decimal", "fraction"] = "int"


class CreateVariantSetRequest(BaseModel):
    task_id: int
    n_variants: int = Field(ge=2, le=10)
    fixture_id: str = Field(min_length=1, max_length=100)
    expected_answer: str = ""
    params: dict[str, Any] = Field(default_factory=dict)
    variation_types: list[VariationType] | None = None
    quality_mode: Literal["fast", "full"] = "full"
    require_unique_answers: bool = True
    locked_fragments: list[str] = Field(default_factory=list, max_length=20)
    number_range: NumberRangeParams | None = None

    @field_validator("variation_types")
    @classmethod
    def _validate_variation_types(
        cls, value: list[VariationType] | None
    ) -> list[VariationType] | None:
        if value is None:
            return None
        invalid = [t for t in value if t not in VALID_VARIATION_TYPES]
        if invalid:
            raise ValueError(
                f"invalid variation_types: {invalid}; "
                f"allowed: {sorted(VALID_VARIATION_TYPES)}"
            )
        return value

    @field_validator("locked_fragments")
    @classmethod
    def _validate_locked_fragments(cls, value: list[str]) -> list[str]:
        return normalize_locked_fragments(value)


class CreateVariantSetResponse(BaseModel):
    variant_set_id: int
    job_id: int
    status: Literal["pending", "queued", "running", "ok", "failed", "partial"]
    idempotent_replay: bool


class VariantResponse(BaseModel):
    id: int
    idx: int
    content: str
    content_html: str | None = None
    answer: str | None
    judge_results_json: dict | None
    is_locked_by_user: bool

    model_config = {"from_attributes": True}


class LatestJobResponse(BaseModel):
    id: int
    status: str
    step: str | None
    error_code: str | None
    error_detail: str | None
    started_at: datetime | None
    finished_at: datetime | None
    llm_wallclock_ms: int
    llm_calls_total: int = 0
    llm_calls_skipped: int = 0
    llm_tokens_total: int = 0

    model_config = {"from_attributes": True}


class VariantSetResponse(BaseModel):
    id: int
    task_id: int
    n_variants: int
    status: str
    created_at: datetime
    # Surfaced for the trust-strip in the UI (P1-1, REVIEW-2026-05-21 §6.2).
    # Always populated — see VariantSet model: NOT NULL columns.
    policy_name: str
    policy_version: str
    profile: dict | None
    quality_mode: Literal["fast", "full"] = "full"
    variants: list[VariantResponse]
    latest_job: LatestJobResponse | None
    # Advisory methodical-compliance result (decoupled check). None until the
    # teacher runs POST /variant_sets/{id}/methodical-check. Never gates output.
    methodical_advice: dict | None = None


class RegenerateResponse(BaseModel):
    job_id: int
    variant_set_id: int
    variant_idx: int
    status: Literal["queued"]


class PatchVariantContentRequest(BaseModel):
    content: str | None = Field(default=None, min_length=1, max_length=10_000)
    content_html: str | None = Field(default=None, min_length=1, max_length=200_000)
    answer: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def require_content_field(self) -> PatchVariantContentRequest:
        if self.content is None and self.content_html is None:
            raise ValueError("at least one of content or content_html is required")
        return self


class RefineVariantRequest(BaseModel):
    instruction: str = Field(min_length=1, max_length=500)


class RollbackVariantRequest(BaseModel):
    event_id: int = Field(ge=1)


# Cap materials per check to keep the advisor prompt bounded.
MAX_MATERIALS_PER_CHECK = 5


class MethodicalCheckRequest(BaseModel):
    """Decoupled advisory check against methodical materials.

    Either pass explicit ``material_ids`` or set ``auto=true`` to auto-select
    the user's materials matching the task's subject/grade (plus general ones).
    """

    material_ids: list[int] | None = Field(default=None, max_length=MAX_MATERIALS_PER_CHECK)
    auto: bool = False
    fixture_id: str | None = Field(default=None, max_length=100)

    @model_validator(mode="after")
    def require_selection(self) -> MethodicalCheckRequest:
        if not self.auto and not self.material_ids:
            raise ValueError("provide material_ids or set auto=true")
        return self


# --- Helpers ---------------------------------------------------------------

def _canonical_params(body: CreateVariantSetRequest) -> dict[str, Any]:
    """Merge n_variants/fixture_id into params so the idempotency key
    distinguishes them — otherwise two requests with different n_variants
    would collapse onto the same key."""
    raw_types = (
        body.variation_types
        if body.variation_types is not None
        else body.params.get("variation_types")
    )
    variation_types = normalize_variation_types(raw_types)
    quality_mode = body.quality_mode
    if quality_mode not in ("fast", "full"):
        quality_mode = "full"
    require_unique = body.params.get("require_unique_answers", body.require_unique_answers)
    if not isinstance(require_unique, bool):
        require_unique = body.require_unique_answers
    locked = normalize_locked_fragments(
        body.locked_fragments or body.params.get("locked_fragments")
    )
    nr_raw = body.number_range.model_dump() if body.number_range else body.params.get("number_range")
    number_range = normalize_number_range(nr_raw)
    out: dict[str, Any] = {
        **body.params,
        "n_variants": body.n_variants,
        "fixture_id": body.fixture_id,
        "expected_answer": body.expected_answer,
        "variation_types": variation_types,
        "quality_mode": quality_mode,
        "require_unique_answers": require_unique,
        "locked_fragments": locked,
    }
    if number_range is not None:
        out["number_range"] = number_range
    return out


async def _latest_job(session: AsyncSession, variant_set_id: int) -> GenerationJob | None:
    result = await session.execute(
        select(GenerationJob)
        .where(GenerationJob.variant_set_id == variant_set_id)
        .order_by(GenerationJob.id.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def _variant_set_response(
    session: AsyncSession,
    variant_set: VariantSet,
) -> VariantSetResponse:
    latest = await _latest_job(session, variant_set.id)
    params = variant_set.params_json or {}
    qm = params.get("quality_mode", "full")
    if qm not in ("fast", "full"):
        qm = "full"
    return VariantSetResponse(
        id=variant_set.id,
        task_id=variant_set.task_id,
        n_variants=variant_set.n_variants,
        status=variant_set.status,
        created_at=variant_set.created_at,
        policy_name=variant_set.policy_name,
        policy_version=variant_set.policy_version,
        profile=variant_set.analyzed_profile_json,
        quality_mode=qm,
        variants=sorted(
            [VariantResponse.model_validate(v) for v in variant_set.variants],
            key=lambda v: v.idx,
        ),
        latest_job=LatestJobResponse.model_validate(latest) if latest else None,
        methodical_advice=variant_set.methodical_advice_json,
    )


# --- Routes ----------------------------------------------------------------

@router.post(
    "",
    response_model=CreateVariantSetResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def create_variant_set(
    body: CreateVariantSetRequest,
    request: Request,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> CreateVariantSetResponse:
    task = await load_owned_task(session, body.task_id, user.id)

    canonical = _canonical_params(body)
    key = compute_idempotency_key(
        task_id=task.id, params=canonical, user_id=user.id
    )

    # Idempotent replay: same (user, task, params) → return the existing
    # set + its latest job. UI keeps polling that job_id.
    existing = (await session.execute(
        select(VariantSet).where(VariantSet.idempotency_key == key)
    )).scalar_one_or_none()
    if existing is not None:
        latest = await _latest_job(session, existing.id)
        if existing.status == "failed":
            enforce_generate_limit(user.id)
            await session.execute(delete(Variant).where(Variant.variant_set_id == existing.id))
            existing.status = "pending"
            existing.analyzed_profile_json = None
            job = GenerationJob(variant_set_id=existing.id, status="queued")
            session.add(job)
            await session.commit()

            request_id = getattr(request.state, "request_id", None)
            spawn_job(
                request.app,
                variant_set_id=existing.id,
                job_id=job.id,
                task_id=task.id,
                user_id=user.id,
                task_text=task.original_text,
                expected_answer=body.expected_answer,
                n_variants=body.n_variants,
                fixture_id=body.fixture_id,
                request_id=request_id,
                cached_profile=task.analyzed_json,
                quality_mode=canonical.get("quality_mode", "full"),
            )

            return CreateVariantSetResponse(
                variant_set_id=existing.id,
                job_id=job.id,
                status="queued",
                idempotent_replay=False,
            )
        return CreateVariantSetResponse(
            variant_set_id=existing.id,
            job_id=latest.id if latest else 0,
            status=existing.status,
            idempotent_replay=True,
        )

    policy = resolve_policy_for_subject(
        task.subject,
        course_slug=task.course_slug,
        method_family=None,
    )

    vs = VariantSet(
        task_id=task.id,
        n_variants=body.n_variants,
        params_json=canonical,
        policy_name=policy.policy_name,
        policy_version=policy.policy_version,
        prompt_versions_json={},
        status="pending",
        idempotency_key=key,
    )
    session.add(vs)
    try:
        await session.flush()  # surface UNIQUE before we add the job row
    except IntegrityError:
        # Lost the race: another concurrent POST inserted the same key.
        # Roll back and serve the existing row.
        await session.rollback()
        existing = (await session.execute(
            select(VariantSet).where(VariantSet.idempotency_key == key)
        )).scalar_one_or_none()
        if existing is None:
            # Shouldn't happen — UNIQUE fired but row vanished.
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="idempotency race resolution failed",
            )
        latest = await _latest_job(session, existing.id)
        if existing.status == "failed":
            enforce_generate_limit(user.id)
            await session.execute(delete(Variant).where(Variant.variant_set_id == existing.id))
            existing.status = "pending"
            existing.analyzed_profile_json = None
            job = GenerationJob(variant_set_id=existing.id, status="queued")
            session.add(job)
            await session.commit()

            request_id = getattr(request.state, "request_id", None)
            spawn_job(
                request.app,
                variant_set_id=existing.id,
                job_id=job.id,
                task_id=task.id,
                user_id=user.id,
                task_text=task.original_text,
                expected_answer=body.expected_answer,
                n_variants=body.n_variants,
                fixture_id=body.fixture_id,
                request_id=request_id,
                cached_profile=task.analyzed_json,
                quality_mode=canonical.get("quality_mode", "full"),
            )

            return CreateVariantSetResponse(
                variant_set_id=existing.id,
                job_id=job.id,
                status="queued",
                idempotent_replay=False,
            )
        return CreateVariantSetResponse(
            variant_set_id=existing.id,
            job_id=latest.id if latest else 0,
            status=existing.status,
            idempotent_replay=True,
        )

    enforce_generate_limit(user.id)

    job = GenerationJob(variant_set_id=vs.id, status="queued")
    session.add(job)
    await session.commit()
    # Commit BEFORE spawning so the worker (its own session) can read the rows.

    request_id = getattr(request.state, "request_id", None)
    spawn_job(
        request.app,
        variant_set_id=vs.id,
        job_id=job.id,
        task_id=task.id,
        user_id=user.id,
        task_text=task.original_text,
        expected_answer=body.expected_answer,
        n_variants=body.n_variants,
        fixture_id=body.fixture_id,
        request_id=request_id,
        cached_profile=task.analyzed_json,
        quality_mode=canonical.get("quality_mode", "full"),
    )

    return CreateVariantSetResponse(
        variant_set_id=vs.id,
        job_id=job.id,
        status="queued",
        idempotent_replay=False,
    )


@router.get("/by_task/{task_id}/latest", response_model=VariantSetResponse | None)
async def get_latest_variant_set_for_task(
    task_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> VariantSetResponse | None:
    """Return the latest ready variant set for a task, if one exists."""
    task = await load_owned_task(session, task_id, user.id)
    variant_set = (await session.execute(
        select(VariantSet)
        .where(
            VariantSet.task_id == task.id,
            VariantSet.status.in_(["ok", "partial"]),
        )
        .options(selectinload(VariantSet.variants))
        .order_by(VariantSet.created_at.desc(), VariantSet.id.desc())
        .limit(1)
    )).scalar_one_or_none()
    if variant_set is None:
        return None
    return await _variant_set_response(session, variant_set)


@router.get("/{variant_set_id}", response_model=VariantSetResponse)
async def get_variant_set(
    variant_set_id: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> VariantSetResponse:
    vs = (await session.execute(
        select(VariantSet)
        .where(VariantSet.id == variant_set_id)
        .options(selectinload(VariantSet.variants))
    )).scalar_one_or_none()
    if vs is None:
        raise HTTPException(status_code=404, detail="variant_set not found")

    # Ownership via the parent task.
    await load_owned_task(session, vs.task_id, user.id)

    return await _variant_set_response(session, vs)


@router.post(
    "/{variant_set_id}/methodical-check",
    response_model=dict,
)
async def methodical_check(
    variant_set_id: int,
    body: MethodicalCheckRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    """Advisory compliance of a finished set vs. methodical materials.

    Decoupled from generation: reads the already-stored variants + reference +
    selected materials, runs the advisor LLM once, and writes
    ``variant_sets.methodical_advice_json``. Never touches idempotency_key or
    params_json, and never creates a new set. Fail-open: advisor errors yield
    ``status=error`` with empty notes; the set and its variants are untouched.
    """
    from datetime import timezone

    from sqlalchemy import select as _select

    from apps.api.db.models import MethodicalMaterial
    from apps.api.pipeline.methodical_advisor import (
        MaterialContext,
        methodical_advice,
    )
    from apps.api.pipeline.schemas import (
        GeneratedVariant,
        GeneratorOutput,
        MethodicalAdvice,
    )

    vs = (
        await session.execute(
            select(VariantSet)
            .where(VariantSet.id == variant_set_id)
            .options(selectinload(VariantSet.variants))
        )
    ).scalar_one_or_none()
    if vs is None:
        raise HTTPException(status_code=404, detail="variant_set not found")

    task = await load_owned_task(session, vs.task_id, user.id)

    if vs.status not in ("ok", "partial"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="variant_set is not in a terminal state — cannot check",
        )

    ordered = sorted(vs.variants, key=lambda v: v.idx)
    if len(ordered) < 2:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="not enough variants to check",
        )

    # Resolve materials (ownership-checked). Auto = subject/grade match + general.
    if body.auto:
        rows = list(
            (
                await session.execute(
                    _select(MethodicalMaterial).where(
                        MethodicalMaterial.user_id == user.id
                    )
                )
            ).scalars().all()
        )
        materials = [
            m
            for m in rows
            if m.scope == "general"
            or (
                m.subject == task.subject
                and (m.grade_level is None or m.grade_level == task.grade_level)
            )
        ][:MAX_MATERIALS_PER_CHECK]
    else:
        ids = body.material_ids or []
        if len(ids) > MAX_MATERIALS_PER_CHECK:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"at most {MAX_MATERIALS_PER_CHECK} materials per check",
            )
        materials = []
        for mid in ids:
            m = await session.get(MethodicalMaterial, mid)
            if m is None or m.user_id != user.id:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="material not found",
                )
            materials.append(m)

    now_iso = datetime.now(tz=timezone.utc).isoformat()
    material_ids = [m.id for m in materials]

    # No materials → nothing to compare against; aligned by definition.
    if not materials:
        advice = MethodicalAdvice(
            status="ok",
            notes=[],
            material_ids=[],
            checked_at=now_iso,
        )
        vs.methodical_advice_json = advice.model_dump()
        await session.commit()
        return advice.model_dump()

    # Re-index variants 0..N-1 for the advisor payload; map back to original idx.
    payload_to_original = {i: v.idx for i, v in enumerate(ordered)}
    generator_output = GeneratorOutput(
        variants=[
            GeneratedVariant(
                idx=i,
                text=v.content or "—",
                answer=(v.answer or "—"),
            )
            for i, v in enumerate(ordered)
        ]
    )
    material_ctx = [
        MaterialContext(
            title=m.title, material_type=m.material_type, text=m.extracted_text
        )
        for m in materials
    ]
    fixture_id = body.fixture_id or f"set-{vs.id}"

    try:
        advice = methodical_advice(
            reference_text=task.original_text,
            variants=generator_output,
            materials=material_ctx,
            fixture_id=fixture_id,
        )
    except LLMError as exc:
        advice = MethodicalAdvice(
            status="error",
            notes=[],
            material_ids=material_ids,
            checked_at=now_iso,
            error=str(exc),
        )
        vs.methodical_advice_json = advice.model_dump()
        await session.commit()
        return advice.model_dump()

    # Remap advisor note indexes back to original variant idx; drop OOB refs.
    for note in advice.notes:
        note.variant_indexes = [
            payload_to_original[i]
            for i in note.variant_indexes
            if i in payload_to_original
        ]
    advice.material_ids = material_ids
    advice.checked_at = now_iso

    vs.methodical_advice_json = advice.model_dump()
    await session.commit()
    return advice.model_dump()


@router.post(
    "/{variant_set_id}/variants/{variant_idx}/regenerate",
    response_model=RegenerateResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def regenerate_variant(
    variant_set_id: int,
    variant_idx: int,
    request: Request,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> RegenerateResponse:
    """Regenerate a single variant in-place (Day 6)."""
    vs = (await session.execute(
        select(VariantSet)
        .where(VariantSet.id == variant_set_id)
        .options(selectinload(VariantSet.variants))
    )).scalar_one_or_none()
    if vs is None:
        raise HTTPException(status_code=404, detail="variant_set not found")

    # Ownership check.
    task = await load_owned_task(session, vs.task_id, user.id)

    if vs.status not in ("ok", "partial"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="variant_set is not in a terminal state — cannot regenerate",
        )

    # No concurrent generation/regeneration on the same set.
    in_flight = (await session.execute(
        select(GenerationJob)
        .where(
            GenerationJob.variant_set_id == variant_set_id,
            GenerationJob.status.in_(["queued", "running"]),
        )
    )).scalar_one_or_none()
    if in_flight is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="another generation is in progress for this variant set",
        )

    # Find the target variant.
    variant_row = next(
        (v for v in vs.variants if v.idx == variant_idx), None
    )
    if variant_row is None:
        raise HTTPException(status_code=404, detail="variant not found")

    if variant_row.is_locked_by_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="variant is locked by user — cannot regenerate",
        )

    enforce_generate_limit(user.id)

    job = GenerationJob(variant_set_id=vs.id, status="queued", step="regenerate")
    session.add(job)
    await record_modification_event(
        session,
        user_id=user.id,
        event_type="variant_regenerated",
        task_id=vs.task_id,
        variant_set_id=variant_set_id,
        variant_id=variant_row.id,
        detail={"variant_idx": variant_idx},
    )
    await session.commit()

    request_id = getattr(request.state, "request_id", None)
    params = vs.params_json or {}
    spawn_regenerate_job(
        request.app,
        variant_set_id=vs.id,
        job_id=job.id,
        variant_id=variant_row.id,
        target_idx=variant_idx,
        task_text=task.original_text,
        expected_answer=params.get("expected_answer", ""),
        fixture_id=params.get("fixture_id", "m01"),
        request_id=request_id,
    )

    return RegenerateResponse(
        job_id=job.id,
        variant_set_id=vs.id,
        variant_idx=variant_idx,
        status="queued",
    )


@router.patch(
    "/{variant_set_id}/variants/{variant_idx}",
    response_model=VariantResponse,
)
async def patch_variant_content(
    variant_set_id: int,
    variant_idx: int,
    body: PatchVariantContentRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> VariantResponse:
    """Save teacher edits to variant content and optional answer."""
    vs = (await session.execute(
        select(VariantSet)
        .where(VariantSet.id == variant_set_id)
        .options(selectinload(VariantSet.variants))
    )).scalar_one_or_none()
    if vs is None:
        raise HTTPException(status_code=404, detail="variant_set not found")

    await load_owned_task(session, vs.task_id, user.id)

    variant_row = next((v for v in vs.variants if v.idx == variant_idx), None)
    if variant_row is None:
        raise HTTPException(status_code=404, detail="variant not found")

    before = {
        "content": variant_row.content,
        "content_html": variant_row.content_html,
        "answer": variant_row.answer,
    }
    if body.content_html is not None:
        clean = sanitize_html(body.content_html)
        variant_row.content_html = clean
        variant_row.content = html_to_plain_text(clean)
    elif body.content is not None:
        variant_row.content = body.content
        variant_row.content_html = None
    if body.answer is not None:
        variant_row.answer = body.answer
    variant_row.is_locked_by_user = True
    await record_modification_event(
        session,
        user_id=user.id,
        event_type="variant_edited",
        task_id=vs.task_id,
        variant_set_id=variant_set_id,
        variant_id=variant_row.id,
        detail={"variant_idx": variant_idx, "before": before},
    )
    await session.commit()
    await session.refresh(variant_row)
    return VariantResponse.model_validate(variant_row)


@router.post(
    "/{variant_set_id}/variants/{variant_idx}/rollback",
    response_model=VariantResponse,
)
async def rollback_variant(
    variant_set_id: int,
    variant_idx: int,
    body: RollbackVariantRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> VariantResponse:
    """Restore variant text from a prior ``variant_edited`` event snapshot."""
    from apps.api.db.models import ModificationEvent

    vs = (await session.execute(
        select(VariantSet)
        .where(VariantSet.id == variant_set_id)
        .options(selectinload(VariantSet.variants))
    )).scalar_one_or_none()
    if vs is None:
        raise HTTPException(status_code=404, detail="variant_set not found")

    await load_owned_task(session, vs.task_id, user.id)

    variant_row = next((v for v in vs.variants if v.idx == variant_idx), None)
    if variant_row is None:
        raise HTTPException(status_code=404, detail="variant not found")

    event = await session.get(ModificationEvent, body.event_id)
    if (
        event is None
        or event.user_id != user.id
        or event.event_type != "variant_edited"
        or event.variant_id != variant_row.id
    ):
        raise HTTPException(status_code=404, detail="rollback event not found")

    detail = event.detail_json or {}
    before = detail.get("before")
    if not isinstance(before, dict):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="event has no restorable snapshot",
        )

    variant_row.content = str(before.get("content", variant_row.content))
    variant_row.content_html = before.get("content_html")
    if before.get("answer") is not None:
        variant_row.answer = str(before["answer"])
    variant_row.is_locked_by_user = True

    await record_modification_event(
        session,
        user_id=user.id,
        event_type="variant_edited",
        task_id=vs.task_id,
        variant_set_id=variant_set_id,
        variant_id=variant_row.id,
        detail={
            "variant_idx": variant_idx,
            "rollback_from_event_id": body.event_id,
        },
    )
    await session.commit()
    await session.refresh(variant_row)
    return VariantResponse.model_validate(variant_row)


@router.delete(
    "/{variant_set_id}/variants/{variant_idx}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_variant(
    variant_set_id: int,
    variant_idx: int,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    """Remove one variant from a completed set (minimum 2 remain)."""
    vs = (await session.execute(
        select(VariantSet)
        .where(VariantSet.id == variant_set_id)
        .options(selectinload(VariantSet.variants))
    )).scalar_one_or_none()
    if vs is None:
        raise HTTPException(status_code=404, detail="variant_set not found")

    await load_owned_task(session, vs.task_id, user.id)

    if vs.status not in ("ok", "partial"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="variant_set is not in a terminal state",
        )

    in_flight = (await session.execute(
        select(GenerationJob)
        .where(
            GenerationJob.variant_set_id == variant_set_id,
            GenerationJob.status.in_(["queued", "running"]),
        )
    )).scalar_one_or_none()
    if in_flight is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="another generation is in progress for this variant set",
        )

    if len(vs.variants) <= 2:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="cannot delete: at least 2 variants required",
        )

    variant_row = next((v for v in vs.variants if v.idx == variant_idx), None)
    if variant_row is None:
        raise HTTPException(status_code=404, detail="variant not found")

    deleted_idx = variant_row.idx
    snapshot = {
        "content": variant_row.content,
        "content_html": variant_row.content_html,
        "answer": variant_row.answer,
        "judge_results_json": variant_row.judge_results_json,
    }
    await session.delete(variant_row)
    await session.flush()

    others = (await session.execute(
        select(Variant)
        .where(Variant.variant_set_id == variant_set_id)
        .order_by(Variant.idx)
    )).scalars().all()
    for other in others:
        if other.idx > deleted_idx:
            other.idx -= 1

    vs.n_variants = len(others)
    await record_modification_event(
        session,
        user_id=user.id,
        event_type="variant_deleted",
        task_id=vs.task_id,
        variant_set_id=variant_set_id,
        variant_id=None,
        detail={"variant_idx": deleted_idx, "snapshot": snapshot},
    )
    await session.commit()


@router.post(
    "/{variant_set_id}/variants/{variant_idx}/refine",
    response_model=VariantResponse,
)
async def refine_variant(
    variant_set_id: int,
    variant_idx: int,
    body: RefineVariantRequest,
    request: Request,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> VariantResponse:
    """Refine one variant with a natural-language teacher instruction."""
    vs = (await session.execute(
        select(VariantSet)
        .where(VariantSet.id == variant_set_id)
        .options(selectinload(VariantSet.variants))
    )).scalar_one_or_none()
    if vs is None:
        raise HTTPException(status_code=404, detail="variant_set not found")

    task = await load_owned_task(session, vs.task_id, user.id)

    if vs.status not in ("ok", "partial"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="variant_set is not ready for refinement",
        )

    variant_row = next((v for v in vs.variants if v.idx == variant_idx), None)
    if variant_row is None:
        raise HTTPException(status_code=404, detail="variant not found")

    params = vs.params_json or {}
    fixture_id = str(params.get("fixture_id", "m01"))
    request_id = getattr(request.state, "request_id", None)

    try:
        refined = await asyncio.to_thread(
            refine_variant_text,
            task_text=task.original_text,
            variant_content=variant_row.content,
            variant_answer=variant_row.answer,
            instruction=body.instruction,
            fixture_id=fixture_id,
            request_id=request_id,
        )
    except LLMError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(e),
        ) from e

    variant_row.content = refined.content
    variant_row.content_html = None
    variant_row.is_locked_by_user = False
    if refined.answer is not None:
        variant_row.answer = refined.answer
    await session.commit()
    await session.refresh(variant_row)
    return VariantResponse.model_validate(variant_row)
