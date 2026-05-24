"""Fast tests for random_uniform assignment (plan §6)."""

from __future__ import annotations

import pytest

from apps.api.classes.assign import MemberParticipation, plan_random_uniform
from apps.api.db.models import Variant


def _variant(vid: int, idx: int) -> Variant:
    return Variant(id=vid, variant_set_id=1, idx=idx, content="x", answer="1")


@pytest.mark.fast
def test_assign_uniform_distribution_20_over_5() -> None:
    members = [
        MemberParticipation(member_id=i, on_site=True, remote=False) for i in range(20)
    ]
    variants = [_variant(i + 1, i) for i in range(5)]
    plan = plan_random_uniform(members, variants, seed="test-seed-1")
    assert len(plan.rows) == 20
    counts: dict[int, int] = {}
    for row in plan.rows:
        counts[row.variant_index] = counts.get(row.variant_index, 0) + 1
    assert set(counts.keys()) == {1, 2, 3, 4, 5}
    assert all(c == 4 for c in counts.values())


@pytest.mark.fast
def test_assign_skips_inactive_members() -> None:
    members = [
        MemberParticipation(1, on_site=True, remote=False),
        MemberParticipation(2, on_site=False, remote=False),
    ]
    plan = plan_random_uniform(members, [_variant(1, 0)], seed="s")
    assert len(plan.rows) == 1
    assert plan.rows[0].member_id == 1


@pytest.mark.fast
def test_assign_reproducible_with_same_seed() -> None:
    members = [MemberParticipation(i, True, False) for i in range(6)]
    variants = [_variant(1, 0), _variant(2, 1)]
    a = plan_random_uniform(members, variants, seed="fixed")
    b = plan_random_uniform(members, variants, seed="fixed")
    assert [(r.member_id, r.variant_id) for r in a.rows] == [
        (r.member_id, r.variant_id) for r in b.rows
    ]
