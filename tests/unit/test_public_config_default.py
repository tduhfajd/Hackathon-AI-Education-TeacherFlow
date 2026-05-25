"""Contract for web public-config fail-closed fallback (T2)."""

from __future__ import annotations

from pathlib import Path

import pytest

pytestmark = pytest.mark.fast

DEFAULT_TS = (
    Path(__file__).resolve().parents[2] / "apps" / "web" / "lib" / "public-config-default.ts"
)


def test_fail_closed_public_config_source() -> None:
    text = DEFAULT_TS.read_text(encoding="utf-8")
    assert "subject_catalog_enabled: false" in text
    assert "subjects_all_enabled: false" in text
    assert '"english"' in text
    assert '"math"' in text


def test_use_public_config_uses_fail_closed_on_fetch_error() -> None:
    hook = (
        Path(__file__).resolve().parents[2]
        / "apps"
        / "web"
        / "lib"
        / "use-public-config.ts"
    ).read_text(encoding="utf-8")
    assert "FAIL_CLOSED_PUBLIC_CONFIG" in hook
    assert "subject_catalog_enabled: true" not in hook
