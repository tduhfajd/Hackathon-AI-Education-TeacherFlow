"""Random uniform assignment of variants to class members (plan §6)."""

from __future__ import annotations

import random
import secrets
from dataclasses import dataclass

from apps.api.db.models import Variant


@dataclass(frozen=True)
class MemberParticipation:
    member_id: int
    on_site: bool
    remote: bool


@dataclass(frozen=True)
class PlannedAssignmentRow:
    member_id: int
    variant_id: int
    variant_index: int
    on_site: bool
    remote: bool


@dataclass(frozen=True)
class AssignmentPlan:
    rows: list[PlannedAssignmentRow]
    variants_repeat: bool
    unused_variants: bool


def new_assignment_seed() -> str:
    return secrets.token_urlsafe(16)


def plan_random_uniform(
    members: list[MemberParticipation],
    variants: list[Variant],
    seed: str,
) -> AssignmentPlan:
    """Shuffle members and round-robin variants. No LLM."""
    active = [m for m in members if m.on_site or m.remote]
    variant_list = sorted(variants, key=lambda v: v.idx)
    if not active or not variant_list:
        return AssignmentPlan(rows=[], variants_repeat=False, unused_variants=False)

    rng = random.Random(seed)
    shuffled = list(active)
    rng.shuffle(shuffled)

    rows: list[PlannedAssignmentRow] = []
    for i, member in enumerate(shuffled):
        variant = variant_list[i % len(variant_list)]
        rows.append(
            PlannedAssignmentRow(
                member_id=member.member_id,
                variant_id=variant.id,
                variant_index=variant.idx + 1,
                on_site=member.on_site,
                remote=member.remote,
            )
        )

    variants_repeat = len(active) > len(variant_list)
    unused_variants = len(variant_list) > len(active)
    return AssignmentPlan(
        rows=rows,
        variants_repeat=variants_repeat,
        unused_variants=unused_variants,
    )
