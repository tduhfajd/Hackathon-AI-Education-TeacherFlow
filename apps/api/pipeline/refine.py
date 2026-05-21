"""Refine a variant with a teacher instruction — single LLM call."""

from __future__ import annotations

from apps.api.llm.dispatcher import get_client
from apps.api.pipeline.schemas import VariantRefinementOutput


def refine_variant_text(
    *,
    task_text: str,
    variant_content: str,
    variant_answer: str | None,
    instruction: str,
    fixture_id: str,
    request_id: str | None = None,
) -> VariantRefinementOutput:
    """Rewrite one variant according to the teacher's instruction."""
    client = get_client()
    return client.call(
        prompt="refine_variant",
        fixture_id=fixture_id,
        schema=VariantRefinementOutput,
        request_id=request_id,
        variables={
            "task_text": task_text,
            "variant_content": variant_content,
            "variant_answer": variant_answer or "",
            "instruction": instruction,
        },
    )
