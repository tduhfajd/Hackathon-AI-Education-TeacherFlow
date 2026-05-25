"use client";

import * as React from "react";

import { Badge } from "@/components/ui/badge";
import type { VariantSet } from "@/lib/api-client";
import { isFastQualityMode, variantSetQualityMode } from "@/lib/quality-mode";
import {
  formatPolicyBadge,
  isBetaSubjectSlug,
} from "@/lib/trust-strip-labels";

/**
 * Trust strip — methodology visible above the variant grid (REVIEW §6.2).
 * Gold-set line reflects the full CI gate (catalog coverage), not
 * how many recorded cassettes exist locally for replay.
 */

/** Pairs in docs/goldset/ — same set `make goldset` runs on every PR (coverage tier). */
const GOLDSET_TOTAL = 47;
const GOLDSET_SUBJECTS = 26;

const GOLDSET_TOOLTIP =
  `Перед каждым релизом CI прогоняет ${GOLDSET_TOTAL} эталонных пар «задача → вариант» ` +
  `по всем ${GOLDSET_SUBJECTS} предметам каталога на живом GigaChat; порог — не менее 80%. ` +
  "Это полный эталонный набор, а не счётчик отдельных записей в dev-режиме.";

interface Props {
  variantSet: Pick<
    VariantSet,
    | "policy_name"
    | "policy_version"
    | "profile"
    | "variants"
    | "n_variants"
    | "quality_mode"
  >;
}

export function TrustStrip({ variantSet }: Props) {
  const fast = isFastQualityMode(variantSetQualityMode(variantSet));
  const judgesAgreePercent = fast
    ? null
    : computeJudgesAgreePercent(variantSet.variants);
  const policy = formatPolicyBadge(
    variantSet.policy_name,
    variantSet.policy_version
  );
  const profileSubject =
    typeof variantSet.profile?.subject === "string"
      ? variantSet.profile.subject
      : undefined;
  const showBeta = isBetaSubjectSlug(profileSubject);

  return (
    <div
      data-testid="trust-strip"
      data-quality-mode={fast ? "fast" : "full"}
      className="flex flex-wrap items-center gap-2 rounded-lg border border-dashed border-border bg-card px-3 py-2.5 text-xs shadow-none"
      aria-label="Подпись методологии"
    >
      <span className="text-muted-foreground">Методология:</span>
      <Badge tone="neutral" title={policy.title}>
        {policy.label}
      </Badge>
      {showBeta ? (
        <Badge
          tone="warn"
          title="Семья методики ещё не в validated_method_families (demo-grade policies); goldset по предмету всё равно в CI."
        >
          бета-предмет
        </Badge>
      ) : null}
      <Badge tone="neutral" title={GOLDSET_TOOLTIP}>
        эталонный набор: {GOLDSET_TOTAL} задач · {GOLDSET_SUBJECTS} предметов (CI)
      </Badge>
      {fast ? (
        <Badge
          tone="neutral"
          title="Режим «Быстрый»: LLM-судьи (структура, сложность, уникальность) не вызывались — только детерминированные проверки и голосование по их результатам."
        >
          быстрый режим · без LLM-судей
        </Badge>
      ) : judgesAgreePercent !== null ? (
        <Badge
          tone={judgesAgreePercent >= 67 ? "success" : "warn"}
          title="Среднее по всем вариантам набора: доля судей (из трёх), которые одобрили вариант. 100% — все три судьи согласны на каждом варианте."
        >
          судьи согласны на {judgesAgreePercent}%
        </Badge>
      ) : (
        <Badge tone="neutral" title="Идёт оценка вариантов судьями.">
          судьи: оценка…
        </Badge>
      )}
    </div>
  );
}

function computeJudgesAgreePercent(
  variants: Pick<VariantSet["variants"][number], "judge_results_json">[],
): number | null {
  const judged = variants.filter((v) => v.judge_results_json !== null);
  if (judged.length === 0) return null;
  const sum = judged.reduce(
    (acc, v) => acc + (v.judge_results_json?.pass_count ?? 0),
    0,
  );
  return Math.round((sum / (judged.length * 3)) * 100);
}
