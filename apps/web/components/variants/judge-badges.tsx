"use client";

import * as React from "react";

import { ProductIcon } from "@/components/icons/product-icon";
import { Badge } from "@/components/ui/badge";
import { JUDGE_ICONS } from "@/lib/icon-semantics";
import { formatAxisTooltip } from "@/lib/judge-axis-labels";
import type {
  VariantJudgeResults,
  VotingDecision,
} from "@/lib/api-client";

const DECISION_COPY: Record<
  VotingDecision,
  { label: string; tone: "success" | "warn" | "error" | "neutral" }
> = {
  keep: { label: "Можно принять", tone: "success" },
  warn: { label: "Проверьте вручную", tone: "warn" },
  repair: { label: "Лучше перегенерировать", tone: "error" },
  needs_review: { label: "Нужна ваша проверка", tone: "error" },
};

interface Props {
  judges: VariantJudgeResults;
  /** When true, labels say «автопроверки», not «LLM-судьи». */
  fastMode?: boolean;
}

export function JudgeBadges({ judges, fastMode = false }: Props) {
  if (
    judges.draft ||
    judges.decision === "pending" ||
    !judges.structural ||
    !judges.difficulty ||
    !judges.semantic
  ) {
    return null;
  }

  const decision = DECISION_COPY[judges.decision];
  const structuralTone = judges.structural.pass ? "success" : "error";
  const difficultyTone = judges.difficulty.pass ? "success" : "warn";
  const semanticTone = judges.semantic.pass ? "success" : "warn";
  const d = judges.difficulty.delta_estimate;
  const difficultyLabel = judges.difficulty.pass
    ? `Сложность: как эталон (${d >= 0 ? "+" : ""}${d})`
    : d > 0
      ? `Сложность: +${d} к эталону`
      : d < 0
        ? `Сложность: проще на ${Math.abs(d)}`
        : "Сложность: на грани";

  const structuralLabel = judges.structural.pass
    ? `Структура: ок (${judges.structural.score}/10)`
    : `Структура: не совпадает (${judges.structural.score}/10)`;

  const semanticLabel = judges.semantic.pass
    ? `Уникальность: ок (${judges.semantic.score}/10)`
    : `Уникальность: мало отличий (${judges.semantic.score}/10)`;

  return (
    <div className="flex flex-wrap items-center gap-2">
      <Badge tone={decision.tone}>{decision.label}</Badge>
      <Badge
        tone="neutral"
        title={
          fastMode
            ? "Сколько из трёх автоматических проверок прошли (структура, сложность, уникальность) — без вызова LLM-судей."
            : "Сколько из трёх LLM-судей одобрили этот вариант (структура, сложность, уникальность)."
        }
      >
        {judges.pass_count ?? 0} из 3{" "}
        {fastMode ? "автопроверок" : "судей"} одобрили
      </Badge>
      <Badge
        tone={structuralTone}
        title={formatAxisTooltip(
          "structural",
          judges.structural.pass,
          judges.structural.reasoning,
        )}
      >
        <ProductIcon name={JUDGE_ICONS.structural} size="xs" />
        {structuralLabel}
      </Badge>
      <Badge
        tone={difficultyTone}
        title={formatAxisTooltip(
          "difficulty",
          judges.difficulty.pass,
          judges.difficulty.reasoning,
        )}
      >
        <ProductIcon name={JUDGE_ICONS.difficulty} size="xs" />
        {difficultyLabel}
      </Badge>
      <Badge
        tone={semanticTone}
        title={formatAxisTooltip(
          "semantic",
          judges.semantic.pass,
          judges.semantic.reasoning,
        )}
      >
        <ProductIcon name={JUDGE_ICONS.semantic} size="xs" />
        {semanticLabel}
      </Badge>
    </div>
  );
}
