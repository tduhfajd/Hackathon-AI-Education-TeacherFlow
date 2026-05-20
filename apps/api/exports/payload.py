"""Shared export payload builder for PDF/DOCX routes."""

from __future__ import annotations

from apps.api.db.models import Task, VariantSet


def build_variant_set_export_payload(task: Task, vs: VariantSet) -> dict:
    sorted_variants = sorted(vs.variants, key=lambda v: v.idx)
    return {
        "title": task.title,
        "subject": task.subject,
        "policy_version": vs.policy_version,
        "variants": [
            {
                "idx": v.idx + 1,
                "content": v.content,
                "answer": v.answer or "",
            }
            for v in sorted_variants
        ],
    }
