"""Export payload for class assignment handouts and answer keys (plan §8.4)."""

from __future__ import annotations

from typing import Literal

from apps.api.db.models import Task, Variant, VariantSet, VariantSetAssignment
from apps.api.exports.payload import _export_content_html

AssignmentExportMode = Literal["handouts", "answer_key"]


def _variant_by_id(vs: VariantSet) -> dict[int, Variant]:
    return {v.id: v for v in vs.variants}


def build_assignment_export_payload(
    task: Task,
    vs: VariantSet,
    assignment: VariantSetAssignment,
    *,
    mode: AssignmentExportMode,
    show_variant_number: bool = True,
) -> dict:
    variants = _variant_by_id(vs)
    rows_sorted = sorted(
        assignment.rows,
        key=lambda r: (
            r.member.sort_order if r.member else 0,
            r.member_id,
        ),
    )

    export_rows: list[dict] = []
    for row in rows_sorted:
        if mode == "handouts" and not row.on_site:
            continue
        variant = variants.get(row.variant_id)
        if variant is None:
            raise ValueError(f"variant {row.variant_id} not in set")
        display_name = row.member.display_name if row.member else ""
        export_rows.append(
            {
                "display_name": display_name,
                "variant_index": row.variant_index,
                "content_html": _export_content_html(variant.content, variant.content_html),
                "answer": variant.answer or "",
            }
        )

    if not export_rows:
        if mode == "handouts":
            raise ValueError("no on_site students to print")
        raise ValueError("assignment has no rows")

    return {
        "title": task.title,
        "subject": task.subject,
        "class_name": assignment.school_class.name if assignment.school_class else "",
        "policy_version": vs.policy_version,
        "mode": mode,
        "show_variant_number": show_variant_number,
        "rows": export_rows,
    }
