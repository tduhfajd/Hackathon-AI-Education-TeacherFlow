"""Teacher-facing difficulty delta labels for PDF/DOCX export."""

from __future__ import annotations


def difficulty_delta_label(judge_results_json: dict | None) -> str | None:
    """Return compact Δ label from per-variant judge bundle, or None if missing."""
    if not judge_results_json:
        return None
    difficulty = judge_results_json.get("difficulty")
    if not isinstance(difficulty, dict):
        return None
    raw = difficulty.get("delta_estimate")
    if raw is None:
        return None
    try:
        delta = int(raw)
    except (TypeError, ValueError):
        return None
    if delta == 0:
        return "Δ 0"
    return f"Δ {delta:+d}"
