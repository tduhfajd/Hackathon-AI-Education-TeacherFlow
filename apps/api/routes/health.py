"""Liveness + readiness probes.

`/healthz` — am I alive? Process is up, can answer requests. Always 200
unless the worker is dying. Used by docker compose healthcheck and nginx
upstream check.

`/readyz` — can I serve traffic? Aggregates dependency checks (DB, Redis,
GigaChat reachable, certificate not expired). Returns 200 only when all
required checks pass; 503 with a `checks` payload otherwise so monitoring
can show *what* is broken.

Right now (Day 1 PR #3) both endpoints return 200 with `checks=skipped` for
dependencies — DB/Redis/GigaChat clients land in PR #4 and #5. The contract
shape is locked, so callers (nginx, docker, monitoring) don't need to change
when checks light up.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import text

from apps.api.db.session import _async_session_factory

router = APIRouter(tags=["health"])

CheckStatus = Literal["ok", "fail", "skipped"]


class HealthResponse(BaseModel):
    ok: bool
    service: str = "teacherflow-api"
    timestamp: str


class ReadyCheck(BaseModel):
    status: CheckStatus
    detail: str | None = None


class ReadyResponse(BaseModel):
    ok: bool
    checks: dict[str, ReadyCheck]
    timestamp: str


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


async def _check_database() -> ReadyCheck:
    try:
        async with _async_session_factory()() as session:
            await session.execute(text("SELECT 1"))
        return ReadyCheck(status="ok")
    except Exception as exc:  # noqa: BLE001 — surface dependency failure to monitoring
        return ReadyCheck(status="fail", detail=str(exc)[:200])


@router.get("/healthz", response_model=HealthResponse, summary="Liveness probe")
async def healthz() -> HealthResponse:
    return HealthResponse(ok=True, timestamp=_now_iso())


@router.get("/readyz", response_model=ReadyResponse, summary="Readiness probe")
async def readyz() -> JSONResponse:
    checks: dict[str, ReadyCheck] = {
        "database": await _check_database(),
        # Redis client not wired yet — rate limits use in-process store for MVP.
        "redis": ReadyCheck(status="skipped", detail="no redis client in hot path"),
        # GigaChat is probed by goldset CI, not on every readiness poll (avoids OAuth noise).
        "gigachat": ReadyCheck(status="skipped", detail="checked via goldset gate, not readyz"),
    }
    overall_ok = all(c.status != "fail" for c in checks.values())
    payload = ReadyResponse(ok=overall_ok, checks=checks, timestamp=_now_iso())
    code = status.HTTP_200_OK if overall_ok else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(status_code=code, content=payload.model_dump())
