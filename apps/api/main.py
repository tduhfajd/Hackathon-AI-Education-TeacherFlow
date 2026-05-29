"""FastAPI application entry point.

Run locally:
    uvicorn apps.api.main:app --reload --port 8000

Production (docker entrypoint):
    uvicorn apps.api.main:app --host 0.0.0.0 --port 8000

Day 4 PR #18 adds the async-worker layer: variant-set / job routes plus a
lifespan that tracks background asyncio.Tasks so shutdown can wait briefly
for in-flight pipelines before cancelling (avoids losing jobs on a fast
deploy without blocking the deploy indefinitely).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apps.api.config import get_settings
from apps.api.middleware import RequestIDMiddleware
from apps.api.pipeline.job_runner import recover_interrupted_jobs
from apps.api.ratelimit import RateLimitMiddleware
from apps.api.routes import (
    assignments,
    auth,
    classes,
    config_public,
    exports,
    health,
    jobs,
    library,
    media,
    methodical,
    root,
    share,
    stats,
    subjects,
    tasks,
    variants,
)

logger = logging.getLogger(__name__)

# How long shutdown waits for in-flight pipelines before cancelling. Bounded
# so a single stuck job can't block a deploy; tuned to the pipeline's typical
# 5-15s wall-clock.
_SHUTDOWN_DRAIN_SECONDS = 5.0


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.background_tasks = {}
    try:
        recovered_jobs = await recover_interrupted_jobs()
        if recovered_jobs:
            logger.warning(
                "lifespan startup: recovered %d interrupted job(s)",
                recovered_jobs,
            )
        yield
    finally:
        tasks_list = list(app.state.background_tasks.values())
        if tasks_list:
            done, pending = await asyncio.wait(tasks_list, timeout=_SHUTDOWN_DRAIN_SECONDS)
            for t in pending:
                t.cancel()
            if pending:
                logger.warning(
                    "lifespan shutdown: cancelled %d in-flight jobs after %.1fs",
                    len(pending), _SHUTDOWN_DRAIN_SECONDS,
                )


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="TeacherFlow API",
        version="0.1.0",
        description=(
            "REST API сервиса TeacherFlow — генерация вариантов учебных заданий, "
            "контроль сложности, экспорт и публичные ссылки для учеников. "
            "Документация: /docs · лендинг: /"
        ),
        lifespan=lifespan,
    )

    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(root.router)
    app.include_router(config_public.router)
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(classes.router)
    app.include_router(subjects.router)
    app.include_router(tasks.router)
    app.include_router(variants.router)
    app.include_router(assignments.router)
    app.include_router(jobs.router)
    app.include_router(exports.router)
    app.include_router(share.router)
    app.include_router(library.router)
    app.include_router(media.router)
    app.include_router(methodical.router)
    app.include_router(stats.router)

    return app


app = create_app()
