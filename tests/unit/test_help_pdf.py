"""Help PDF build contract — catalog slugs must have static bodies."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
CATALOG = REPO / "apps/web/lib/help/catalog.ts"


def _catalog_slugs() -> list[str]:
    text = CATALOG.read_text(encoding="utf-8")
    return re.findall(r'slug:\s*"([^"]+)"', text)


@pytest.mark.fast
def test_help_pdf_bodies_cover_all_catalog_slugs() -> None:
    from scripts.help_pdf_bodies import BODIES

    slugs = _catalog_slugs()
    assert slugs, "expected HELP_ARTICLES in catalog.ts"
    missing = [s for s in slugs if s not in BODIES]
    assert not missing, f"missing help_pdf_bodies for: {missing}"
