"use client";

import * as React from "react";

import { Badge } from "@/components/ui/badge";
import type { VariantSet } from "@/lib/api-client";

/**
 * Trust strip — "методология видима" badge row over the variant grid
 * (REVIEW-2026-05-21 §6.2 P1-1). Goal: a judge watching the screencast
 * sees in 5 seconds *which* policy ran and *what* the multi-judge
 * consensus is. Three honest signals only:
 *
 *  1. policy v{X}    — "we have a versioned methodology, this run used vX".
 *  2. gold-set Y/Z   — verified-cassette count from the last `make goldset`.
 *                      Hardcoded honestly: only m01 has a recorded cassette
 *                      on the fake backend; the live gate (make goldset on
 *                      GigaChat) is the real number — see README.
 *  3. judges agree N% — average pass_count / 3 across all variants in this
 *                      set. Computed client-side from judge_results_json.
 */

// Honest static count: gold-set/cassettes recorded for the fake/recorded
// replay path. See `apps/api/prompts/fixtures/generator/` and tests/goldset.py
// (skips when fixture is missing). Bump when scripts/regen_goldset.py records
// more cassettes.
const GOLDSET_VERIFIED = 1;
const GOLDSET_TOTAL = 15;

interface Props {
  variantSet: Pick<VariantSet, "policy_name" | "policy_version" | "variants" | "n_variants">;
}

export function TrustStrip({ variantSet }: Props) {
  const judgesAgreePercent = computeJudgesAgreePercent(variantSet.variants);

  return (
    <div
      data-testid="trust-strip"
      className="flex flex-wrap items-center gap-2 rounded-md border border-dashed bg-muted/30 px-3 py-2 text-xs"
      aria-label="Подпись методологии"
    >
      <span className="text-muted-foreground">Методология:</span>
      <Badge
        tone="neutral"
        title={`Версия policy, под которой создавался этот набор. Меняется при пересмотре порогов или осей. policy_name=${variantSet.policy_name}.`}
      >
        policy v{variantSet.policy_version}
      </Badge>
      <Badge
        tone="neutral"
        title={`Сколько эталонных задач прошли проверку на воспроизводимость на этой версии policy. Полный gate — make goldset на живом GigaChat. См. README → секцию «Тесты».`}
      >
        эталонный набор {GOLDSET_VERIFIED} / {GOLDSET_TOTAL} проверено
      </Badge>
      {judgesAgreePercent !== null ? (
        <Badge
          tone={judgesAgreePercent >= 67 ? "success" : "warn"}
          title="Среднее по всем вариантам набора: какой процент из 3 LLM-судей одобрил вариант. 100% — все 3 судьи дали keep на каждом варианте."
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

/**
 * Average of pass_count / 3 across variants that already have judge results.
 * Returns null while none of the variants are judged yet — UI shows a
 * neutral "идёт оценка" placeholder.
 */
function computeJudgesAgreePercent(
  variants: Pick<VariantSet["variants"][number], "judge_results_json">[],
): number | null {
  const judged = variants.filter((v) => v.judge_results_json !== null);
  if (judged.length === 0) return null;
  const sum = judged.reduce(
    (acc, v) => acc + (v.judge_results_json?.pass_count ?? 0),
    0,
  );
  // pass_count is 0..3 per variant → mean over [0..3], scale to %.
  return Math.round((sum / (judged.length * 3)) * 100);
}
