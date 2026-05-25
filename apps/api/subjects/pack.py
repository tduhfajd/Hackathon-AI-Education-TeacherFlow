"""Subject pack JSON for analyzer / generator prompts."""

from __future__ import annotations

import json

from apps.api.subjects.loader import get_subject, resolve_subject_slug


def build_subject_pack_json(
    *,
    task_subject: str | None,
    grade_level: int | None,
    course_slug: str | None,
) -> str:
    """Serialize catalog metadata for LLM prompts (analyzer, generator)."""
    slug = resolve_subject_slug(task_subject) if task_subject else None
    entry = get_subject(slug) if slug else None
    pack: dict[str, object] = {
        "task_subject": slug or (task_subject or "").strip().lower() or None,
        "grade_level": grade_level,
        "course_slug": course_slug,
    }
    if entry is not None:
        pack.update(
            {
                "slug": entry.slug,
                "label": entry.label,
                "method_family": entry.method_family,
                "education_levels": list(entry.education_levels),
                "grades": list(entry.grades),
                "required_status": entry.required_status,
                "courses": [
                    {"slug": c.slug, "label": c.label, "grades": list(c.grades)}
                    for c in entry.courses
                ],
            }
        )
    return json.dumps(pack, ensure_ascii=False, indent=2)
