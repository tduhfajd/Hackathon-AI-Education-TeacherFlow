"use client";

import * as React from "react";

import { ProductIcon } from "@/components/icons/product-icon";
import type { VariantSet } from "@/lib/api-client";
import { isFastQualityMode, variantSetQualityMode } from "@/lib/quality-mode";
import {
  attentionVariantIndices,
  formatAttentionHint,
  variantNeedsSoftReview,
} from "@/lib/variant-attention";

/**
 * Verdict header — binary teacher-facing read-out over the variant grid
 * (REVIEW-2026-05-21 §6.2 P1-3). DESIGN.md: verdict tokens, no emoji.
 */

interface Props {
  variantSet: Pick<VariantSet, "variants" | "quality_mode">;
}

export function VerdictHeader({ variantSet }: Props) {
  const total = variantSet.variants.length;
  const fast = isFastQualityMode(variantSetQualityMode(variantSet));
  const keep = variantSet.variants.filter(
    (v) => v.judge_results_json?.decision === "keep",
  ).length;
  const softReview = variantSet.variants.filter((v) =>
    variantNeedsSoftReview(v.judge_results_json),
  ).length;
  const strongAttention = attentionVariantIndices(variantSet.variants).length;
  const allKeep = total > 0 && keep === total;
  const onlySoftReview =
    total > 0 && strongAttention === 0 && softReview > 0 && keep + softReview === total;

  if (onlySoftReview) {
    return (
      <div
        role="status"
        data-testid="verdict-header"
        data-verdict="soft_review"
        data-quality-mode={fast ? "fast" : "full"}
        className="flex items-start gap-3 rounded-lg border border-[hsl(var(--verdict-warn)/0.35)] bg-card px-4 py-3 text-sm"
      >
        <ProductIcon
          name="shield-check"
          size="md"
          className="mt-0.5 shrink-0 text-[hsl(var(--verdict-warn))]"
        />
        <div>
          <p className="font-semibold text-foreground">
            Можно использовать с быстрой проверкой
          </p>
          <p className="mt-0.5 text-xs text-foreground/80">
            {softReview} из {total} {pluralVariants(total)} с пометкой
            «проверьте бейджи» (2 из 3 судей). Откройте карточки — при
            необходимости примите вручную или перегенерируйте один вариант.
          </p>
        </div>
      </div>
    );
  }

  if (allKeep) {
    return (
      <div
        role="status"
        data-testid="verdict-header"
        data-verdict="ready"
        data-quality-mode={fast ? "fast" : "full"}
        className="flex items-start gap-3 rounded-lg border border-[hsl(var(--verdict-pass)/0.3)] bg-[hsl(var(--verdict-pass-bg))] px-4 py-3 text-sm"
      >
        <ProductIcon
          name="circle-check"
          size="md"
          className="mt-0.5 shrink-0 text-[hsl(var(--verdict-pass))]"
        />
        <div>
          <p className="font-semibold text-[hsl(var(--verdict-pass))]">
            {fast ? "Черновик готов" : "Готово к раздаче"}
          </p>
          <p className="mt-0.5 text-xs text-foreground/80">
            {fast ? (
              <>
                Все {total} {pluralVariants(total)} прошли быстрые
                детерминированные проверки (без LLM-судей). Можно смотреть и
                скачать черновик; для контрольной работы перегенерируйте в
                режиме «Полный».
              </>
            ) : (
              <>
                Все {total} {pluralVariants(total)} прошли консенсус 3
                LLM-судей (keep). Можно экспортировать PDF или раздать
                ссылкой.
              </>
            )}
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
      data-quality-mode={fast ? "fast" : "full"}
      className="flex items-start gap-3 rounded-lg border border-[hsl(var(--surface-attention-border)/0.45)] bg-[hsl(var(--surface-attention))] px-4 py-3 text-sm"
    >
      <ProductIcon
        name="shield-check"
        size="md"
        className="mt-0.5 shrink-0 text-[hsl(var(--verdict-warn))]"
      />
      <div>
        <p className="font-semibold text-[hsl(var(--verdict-warn))]">
          Нужно вмешательство
        </p>
        <p className="mt-0.5 text-xs text-foreground/80">
          {strongAttention} из {total} {pluralVariants(total)} требуют
          внимания
          {fast ? " по быстрым проверкам" : ""}.{" "}
          <a
            href="#variant-cards"
            className="font-medium text-primary underline underline-offset-2 hover:text-primary/90"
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
  const mod10 = n % 10;
  const mod100 = n % 100;
  if (mod10 === 1 && mod100 !== 11) return "вариант";
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14))
    return "варианта";
  return "вариантов";
}
