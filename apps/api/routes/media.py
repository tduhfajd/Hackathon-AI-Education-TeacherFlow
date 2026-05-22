"""Authenticated image uploads for TipTap variants (URL in HTML, bytes on disk)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel

from apps.api.auth.dependencies import get_current_user
from apps.api.config import get_settings
from apps.api.db.models import User
from apps.api.media_store import (
    _ALLOWED_MIME,
    find_media_path,
    save_image,
)

router = APIRouter(prefix="/media", tags=["media"])

_MAX_BYTES = 2 * 1024 * 1024  # 2 MB per image


class MediaUploadResponse(BaseModel):
    url: str
    media_id: str
    content_type: str


@router.post("/upload", response_model=MediaUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_media(
    file: UploadFile,
    user: Annotated[User, Depends(get_current_user)],
) -> MediaUploadResponse:
    _ = user
    content_type = (file.content_type or "").lower()
    if content_type not in _ALLOWED_MIME:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Поддерживаются PNG, JPEG, WebP, GIF",
        )

    data = await file.read()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Пустой файл",
        )
    if len(data) > _MAX_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Изображение больше 2 МБ",
        )

    try:
        media_id, _path = save_image(data=data, content_type=content_type)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=str(exc),
        ) from exc

    settings = get_settings()
    base = settings.public_api_url.rstrip("/")
    ext = _ALLOWED_MIME[content_type]
    url = f"{base}/media/{media_id}{ext}"
    return MediaUploadResponse(url=url, media_id=media_id, content_type=content_type)


@router.get("/{filename}")
async def get_media(filename: str) -> FileResponse:
    """Public read — img src in saved HTML must load without auth."""
    media_id = filename.rsplit(".", 1)[0] if "." in filename else filename
    path = find_media_path(media_id)
    if path is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="not found")
    suffix = path.suffix.lower()
    media_type = next(
        (mime for mime, ext in _ALLOWED_MIME.items() if ext == suffix),
        "application/octet-stream",
    )
    return FileResponse(path, media_type=media_type)
