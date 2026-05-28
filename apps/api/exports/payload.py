"""Shared export payload builder for PDF/DOCX routes."""

from __future__ import annotations

from typing import Literal

from apps.api.db.models import Task, VariantSet
from apps.api.exports.difficulty_label import difficulty_delta_label
from apps.api.exports.fraction_html import wrap_fractions_for_pdf
from apps.api.exports.html_sanitize import sanitize_html
from apps.api.exports.math_render import render_math_in_html
from apps.api.pipeline.worksheet_strip import variant_body_html_for_export


def _export_content_html(content: str, content_html: str | None) -> str:
    raw = variant_body_html_for_export(content, content_html)
    # PDF cannot use KaTeX HTML (WeasyPrint breaks its absolute positioning);
    # ``raw`` already has slash fractions, so we restore stacked layout via
    # plain CSS spans and only run render_math_in_html for the residual
    # \sqrt / \pm-style expressions that survived simplification.
    stacked = wrap_fractions_for_pdf(raw)
    return sanitize_html(render_math_in_html(stacked))

ExportLayout = Literal["handout", "compact"]


def _variant_export_rows(vs: VariantSet) -> list[dict]:
    return [
        {
            "idx": v.idx + 1,
            "content": v.content,
            "content_html": _export_content_html(v.content, v.content_html),
            "answer": v.answer or "",
            "difficulty_label": difficulty_delta_label(v.judge_results_json),
        }
        for v in sorted(vs.variants, key=lambda row: row.idx)
    ]


def build_variant_set_export_payload(
    task: Task,
    vs: VariantSet,
    *,
    layout: ExportLayout = "handout",
    include_answers: bool = True,
    variant_idx: int | None = None,
    answers_only: bool = False,
    student_label: str | None = None,
    show_variant_number: bool = True,
) -> dict:
    rows = _variant_export_rows(vs)
    if variant_idx is not None:
        rows = [r for r in rows if r["idx"] == variant_idx + 1]
        if not rows:
            raise ValueError(f"variant idx {variant_idx} not found")
    return {
        "title": task.title,
        "subject": task.subject,
        "policy_version": vs.policy_version,
        "layout": layout,
        "include_answers": include_answers and not answers_only,
        "answers_only": answers_only,
        "student_label": student_label,
        "show_variant_number": show_variant_number,
        "variants": rows if not answers_only else _variant_export_rows(vs),
    }
