"use client";

import * as React from "react";

import type { VariantSet } from "@/lib/api-client";
import { formatAttentionHint } from "@/lib/variant-attention";

/**
 * Verdict header — binary teacher-facing read-out over the variant grid
 * (REVIEW-2026-05-21 §6.2 P1-3). The grid below has nuance (per-axis
 * scores, deltas, decision badges); this strip exists so the teacher knows
 * in one glance: «can I print this and walk into the classroom or do I
 * need to look closer?». Two states only — anything more is a bug.
 *
 *   ✅ Готово к раздаче (N pass)        — every variant has decision=keep.
 *   ⚠ Нужно вмешательство (M из N)     — one or more variants need warn/repair/review.
 *
 * While generation is running or judges haven't finished, the parent
 * doesn't render this component (state.kind !== "ready").
 */

interface Props {
  variantSet: Pick<VariantSet, "variants">;
}

export function VerdictHeader({ variantSet }: Props) {
  const total = variantSet.variants.length;
  const keep = variantSet.variants.filter(
    (v) => v.judge_results_json?.decision === "keep",
  ).length;
  const allKeep = total > 0 && keep === total;
  const needsAttention = total - keep;

  if (allKeep) {
    return (
      <div
        role="status"
        data-testid="verdict-header"
        data-verdict="ready"
        className="flex items-center gap-3 rounded-md border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm"
      >
        <span aria-hidden className="text-lg">✅</span>
        <div>
          <p className="font-semibold text-emerald-900">
            Готово к раздаче
          </p>
          <p className="text-xs text-emerald-800/80">
            Все {total} {pluralVariants(total)} прошли консенсус 3 судей
            (keep). Можно экспортировать PDF или раздать ссылкой.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div
      role="status"
      data-testid="verdict-header"
      data-verdict="needs_attention"
      className="flex items-center gap-3 rounded-md border border-amber-200 bg-amber-50 px-4 py-3 text-sm"
    >
      <span aria-hidden className="text-lg">⚠️</span>
      <div>
        <p className="font-semibold text-amber-900">
          Нужно вмешательство
        </p>
        <p className="text-xs text-amber-800/80">
          {needsAttention} из {total} {pluralVariants(total)} требуют
          внимания.{" "}
          <a
            href="#variant-cards"
            className="font-medium text-amber-900 underline underline-offset-2 hover:text-amber-950"
          >
            К карточкам ↓
          </a>{" "}
          {formatAttentionHint(variantSet.variants)}
        </p>
      </div>
    </div>
  );
}

function pluralVariants(n: number): string {
  // Russian plural for "вариантов / варианта / вариант".
  const mod10 = n % 10;
  const mod100 = n % 100;
  if (mod10 === 1 && mod100 !== 11) return "вариант";
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return "варианта";
  return "вариантов";
}
