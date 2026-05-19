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


@router.get("/healthz", response_model=HealthResponse, summary="Liveness probe")
async def healthz() -> HealthResponse:
    return HealthResponse(ok=True, timestamp=_now_iso())


@router.get("/readyz", response_model=ReadyResponse, summary="Readiness probe")
async def readyz() -> JSONResponse:
    # Day 1 PR #3: no live dependencies yet. Each future PR flips one check
    # from "skipped" to "ok"/"fail":
    #   - PR #4: gigachat (OAuth token fetchable)
    #   - PR #5: database (SELECT 1) + redis (PING)
    checks: dict[str, ReadyCheck] = {
        "database": ReadyCheck(status="skipped", detail="wired in PR #5"),
        "redis": ReadyCheck(status="skipped", detail="wired in PR #5"),
        "gigachat": ReadyCheck(status="skipped", detail="wired in PR #4"),
    }
    overall_ok = all(c.status != "fail" for c in checks.values())
    payload = ReadyResponse(ok=overall_ok, checks=checks, timestamp=_now_iso())
    code = status.HTTP_200_OK if overall_ok else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(status_code=code, content=payload.model_dump())
