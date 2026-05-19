"""FastAPI application entry point.

Run locally:
    uvicorn apps.api.main:app --reload --port 8000

Production (docker entrypoint):
    uvicorn apps.api.main:app --host 0.0.0.0 --port 8000

Day 1 PR #3 wires only health probes + CORS + correlation-ID. Subsequent
PRs mount more routers under `apps.api.routes.*` — see plan §1.4 for the
full list (auth, tasks, variants, exports, library, share, jobs).
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apps.api.config import get_settings
from apps.api.middleware import RequestIDMiddleware
from apps.api.routes import auth, health, tasks


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="teacherflow-api",
        version="0.1.0",
        description="ИИ-генератор вариантов учебных заданий — backend.",
    )

    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(tasks.router)

    return app


app = create_app()
