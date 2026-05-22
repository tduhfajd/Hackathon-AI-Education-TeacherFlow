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
  keep: { label: "Принять", tone: "success" },
  warn: { label: "С оговоркой", tone: "warn" },
  repair: { label: "Перегенерировать", tone: "error" },
  needs_review: { label: "Требует проверки", tone: "error" },
};

interface Props {
  judges: VariantJudgeResults;
}

export function JudgeBadges({ judges }: Props) {
  const decision = DECISION_COPY[judges.decision];
  const structuralTone = judges.structural.pass ? "success" : "error";
  const difficultyTone = judges.difficulty.pass ? "success" : "warn";
  const semanticTone = judges.semantic.pass ? "success" : "warn";
  const deltaSign =
    judges.difficulty.delta_estimate > 0
      ? "+"
      : judges.difficulty.delta_estimate === 0
      ? "±"
      : "";

  return (
    <div className="flex flex-wrap items-center gap-2">
      <Badge tone={decision.tone}>{decision.label}</Badge>
      <Badge tone="neutral">{judges.pass_count} / 3 судей за</Badge>
      <Badge
        tone={structuralTone}
        title={formatAxisTooltip(
          "structural",
          judges.structural.pass,
          judges.structural.reasoning,
        )}
      >
        <ProductIcon name={JUDGE_ICONS.structural} size="xs" />
        Структура {judges.structural.score}/10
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
        Сложность {deltaSign}
        {judges.difficulty.delta_estimate}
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
        Уникальность {judges.semantic.score}/10
      </Badge>
    </div>
  );
}
