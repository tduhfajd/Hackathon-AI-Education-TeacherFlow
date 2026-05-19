"""Correlation-ID middleware.

Plan §1.2 contract: every request gets an `X-Request-ID` (echoed from the
client if present, otherwise generated). Threaded into logs and LLM calls
downstream so a failed generation can be traced end-to-end on Day 13.

Stored on `request.state.request_id` for handlers; echoed in the response
header so the client (and nginx access log) can correlate the same ID.
"""

from __future__ import annotations

import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

REQUEST_ID_HEADER = "X-Request-ID"


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):  # type: ignore[override]
        incoming = request.headers.get(REQUEST_ID_HEADER)
        request_id = incoming or uuid.uuid4().hex
        request.state.request_id = request_id

        response: Response = await call_next(request)
        response.headers[REQUEST_ID_HEADER] = request_id
        return response
