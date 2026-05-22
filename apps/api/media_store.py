"""User-uploaded images for rich-text variants (disk-backed, no base64 in DB)."""

from __future__ import annotations

import re
import uuid
from pathlib import Path

from apps.api.config import REPO_ROOT, get_settings

_ALLOWED_MIME: dict[str, str] = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/webp": ".webp",
    "image/gif": ".gif",
}

_MEDIA_ID_RE = re.compile(r"^[a-f0-9-]{36}$")


def media_root() -> Path:
    settings = get_settings()
    root = Path(settings.media_root)
    if not root.is_absolute():
        root = REPO_ROOT / root
    root.mkdir(parents=True, exist_ok=True)
    return root


def save_image(*, data: bytes, content_type: str) -> tuple[str, Path]:
    """Persist bytes; return (media_id, absolute path)."""
    ext = _ALLOWED_MIME.get(content_type.lower())
    if ext is None:
        raise ValueError(f"unsupported image type: {content_type}")

    media_id = str(uuid.uuid4())
    dest = media_root() / f"{media_id}{ext}"
    dest.write_bytes(data)
    return media_id, dest


def resolve_media_path(media_id: str, ext: str) -> Path | None:
    if not _MEDIA_ID_RE.match(media_id):
        return None
    path = media_root() / f"{media_id}{ext}"
    return path if path.is_file() else None


def find_media_path(media_id: str) -> Path | None:
    if not _MEDIA_ID_RE.match(media_id):
        return None
    root = media_root()
    for ext in _ALLOWED_MIME.values():
        path = root / f"{media_id}{ext}"
        if path.is_file():
            return path
    return None
