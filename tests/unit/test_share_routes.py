"""Fast tests for share link model constraints."""

from __future__ import annotations

import pytest

from apps.api.db.models import SHARE_KINDS, ShareLink


@pytest.mark.fast
def test_share_kind_check_constraint_present() -> None:
    checks = {
        c.name: str(c.sqltext)
        for c in ShareLink.__table__.constraints
        if c.__class__.__name__ == "CheckConstraint"
    }
    sql = " ".join(checks.values())
    for kind in SHARE_KINDS:
        assert f"'{kind}'" in sql
