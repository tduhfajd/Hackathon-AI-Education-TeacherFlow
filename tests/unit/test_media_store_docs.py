"""Methodical-material document storage in media_store (T3)."""

from __future__ import annotations

from pathlib import Path

import pytest

from apps.api.config import get_settings
from apps.api.media_store import (
    _ALLOWED_DOC_MIME,
    find_document_path,
    save_document,
)

_DOCX_MIME = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
)


@pytest.mark.fast
def test_save_and_find_txt(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MEDIA_ROOT", str(tmp_path / "media"))
    get_settings.cache_clear()
    try:
        blob_ref, path = save_document(data=b"hello", content_type="text/plain")
        assert path.is_file()
        assert path.suffix == ".txt"
        assert find_document_path(blob_ref) == path
    finally:
        get_settings.cache_clear()


@pytest.mark.fast
def test_save_docx_extension(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MEDIA_ROOT", str(tmp_path / "media"))
    get_settings.cache_clear()
    try:
        blob_ref, path = save_document(data=b"PK\x03\x04", content_type=_DOCX_MIME)
        assert path.suffix == ".docx"
        assert find_document_path(blob_ref) == path
    finally:
        get_settings.cache_clear()


@pytest.mark.fast
def test_unsupported_mime_raises() -> None:
    with pytest.raises(ValueError):
        save_document(data=b"x", content_type="application/pdf")


@pytest.mark.fast
def test_find_document_path_rejects_bad_ref() -> None:
    assert find_document_path("not-a-uuid") is None
    # Well-formed uuid that was never written resolves to None.
    assert find_document_path("12345678-1234-1234-1234-123456789abc") is None


@pytest.mark.fast
def test_allowed_doc_mime_is_docx_txt_only() -> None:
    assert set(_ALLOWED_DOC_MIME) == {"text/plain", _DOCX_MIME}
