"""ZIP bundle: one handout PDF per variant (+ optional answers PDF)."""

from __future__ import annotations

import io
import zipfile

from apps.api.exports import render_variant_set_pdf


def render_variant_set_zip(
    payload: dict,
    *,
    include_answers: bool = False,
) -> bytes:
    """Build a ZIP with variant_N.pdf files and optional answers.pdf."""
    buf = io.BytesIO()
    title_slug = _safe_filename(payload.get("title", "worksheet"))

    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for variant in payload["variants"]:
            single = {
                **payload,
                "variants": [variant],
                "layout": "handout",
                "include_answers": False,
                "answers_only": False,
            }
            pdf_bytes = render_variant_set_pdf(single)
            zf.writestr(
                f"{title_slug}_variant_{variant['idx']}.pdf",
                pdf_bytes,
            )

        if include_answers:
            answers_payload = {
                **payload,
                "layout": "handout",
                "include_answers": False,
                "answers_only": True,
            }
            zf.writestr(
                f"{title_slug}_answers.pdf",
                render_variant_set_pdf(answers_payload),
            )

    return buf.getvalue()


def _safe_filename(title: str, *, max_len: int = 40) -> str:
    cleaned = "".join(c if c.isalnum() or c in "-_" else "_" for c in title.strip())
    cleaned = cleaned.strip("_") or "worksheet"
    return cleaned[:max_len]
