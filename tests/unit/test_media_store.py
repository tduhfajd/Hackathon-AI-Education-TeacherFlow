"""Media store for editor image uploads."""

from __future__ import annotations

from pathlib import Path

import pytest

from apps.api.config import get_settings
from apps.api.media_store import find_media_path, media_root, save_image


@pytest.mark.fast
def test_save_and_find_image(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MEDIA_ROOT", str(tmp_path / "media"))
    get_settings.cache_clear()
    try:
        media_id, path = save_image(
            data=b"\x89PNG\r\n\x1a\n",
            content_type="image/png",
        )
        assert path.is_file()
        assert find_media_path(media_id) == path
        assert media_root() == tmp_path / "media"
    finally:
        get_settings.cache_clear()
