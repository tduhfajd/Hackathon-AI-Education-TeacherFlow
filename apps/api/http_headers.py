"""HTTP response headers helpers."""

from __future__ import annotations

import re
from urllib.parse import quote


def attachment_disposition(filename: str) -> dict[str, str]:
    """Build Content-Disposition safe for Starlette (headers encode as latin-1)."""
    ascii_fallback = re.sub(r"[^a-zA-Z0-9._-]+", "_", filename).strip("._") or "download"
    try:
        filename.encode("latin-1")
        return {"Content-Disposition": f'attachment; filename="{filename}"'}
    except UnicodeEncodeError:
        encoded = quote(filename, safe="")
        return {
            "Content-Disposition": (
                f'attachment; filename="{ascii_fallback}"; filename*=UTF-8\'\'{encoded}'
            )
        }
