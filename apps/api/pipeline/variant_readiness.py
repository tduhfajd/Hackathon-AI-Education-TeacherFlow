"""Helpers for variant-set export/share readiness (P4-B progressive UI)."""

from __future__ import annotations

from apps.api.db.models import Variant


def is_draft_judge_payload(judge_results_json: dict | None) -> bool:
    return bool(judge_results_json and judge_results_json.get("draft") is True)


def has_draft_variants(variants: list[Variant]) -> bool:
    return any(is_draft_judge_payload(v.judge_results_json) for v in variants)


def variant_set_ready_for_export(status: str, variants: list[Variant]) -> bool:
    """Final sets only — blocks export while progressive drafts are judging."""
    if status not in ("ok", "partial"):
        return False
    return not has_draft_variants(variants)
