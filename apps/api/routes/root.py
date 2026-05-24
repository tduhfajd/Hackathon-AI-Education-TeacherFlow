"""Public API root — branded landing page at GET /."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from apps.api.config import get_settings
from apps.api.landing import render_api_landing_html

router = APIRouter(tags=["meta"])


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
async def api_root() -> HTMLResponse:
    settings = get_settings()
    return HTMLResponse(
        content=render_api_landing_html(settings),
        headers={"Cache-Control": "public, max-age=300"},
    )
