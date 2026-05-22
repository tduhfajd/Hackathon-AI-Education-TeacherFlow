"""Unit tests for progressive-draft export guards."""

from __future__ import annotations

import pytest

from apps.api.db.models import Variant
from apps.api.pipeline.variant_readiness import (
    has_draft_variants,
    is_draft_judge_payload,
    variant_set_ready_for_export,
)


@pytest.mark.fast
def test_is_draft_judge_payload() -> None:
    assert is_draft_judge_payload({"draft": True, "decision": "pending"})
    assert not is_draft_judge_payload({"decision": "keep"})
    assert not is_draft_judge_payload(None)


@pytest.mark.fast
def test_variant_set_ready_for_export() -> None:
    final = [Variant(variant_set_id=1, idx=0, content="a", judge_results_json={"decision": "keep"})]
    draft = [Variant(variant_set_id=1, idx=0, content="a", judge_results_json={"draft": True})]
    assert variant_set_ready_for_export("ok", final)
    assert variant_set_ready_for_export("partial", final)
    assert not variant_set_ready_for_export("pending", final)
    assert not variant_set_ready_for_export("ok", draft)
    assert has_draft_variants(draft)
