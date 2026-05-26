import type { VariantJudgeResults, VariantPayload } from "@/lib/api-client";
import { isDraftVariant } from "@/lib/api-client";

function resolvedDecision(
  judges: VariantJudgeResults | null | undefined,
): VariantJudgeResults["decision"] | null {
  if (!judges || isDraftVariant(judges) || judges.decision === "pending") {
    return null;
  }
  return judges.decision;
}

/** Yellow card chrome — repair / needs_review only (not soft warn). */
export function variantNeedsAttention(
  judges: VariantJudgeResults | null | undefined,
): boolean {
  const decision = resolvedDecision(judges);
  return decision === "repair" || decision === "needs_review";
}

/** 2/3 judges passed — show badges without alarming frame. */
export function variantNeedsSoftReview(
  judges: VariantJudgeResults | null | undefined,
): boolean {
  return resolvedDecision(judges) === "warn";
}

export function attentionVariantIndices(
  variants: Pick<VariantPayload, "idx" | "judge_results_json">[],
): number[] {
  return variants
    .filter((v) => variantNeedsAttention(v.judge_results_json))
    .map((v) => v.idx + 1);
}

/** Teacher-facing hint under the verdict banner (REVIEW §6.2 P1-3). */
export function formatAttentionHint(
  variants: Pick<VariantPayload, "idx" | "judge_results_json">[],
): string {
  const total = variants.length;
  const nums = attentionVariantIndices(variants);
  if (nums.length === 0) return "";

  const scroll =
    "Прокрутите к карточкам вариантов ниже — у тех, что требуют внимания, жёлтая рамка.";
  const badges =
    "На карточке — цветные бейджи: сколько судей одобрили и что не совпало (структура, сложность, уникальность). Наведите на бейдж или откройте «Что не так». При необходимости — «Перегенерировать».";

  if (nums.length === total) {
    return `${scroll} ${badges}`;
  }
  if (nums.length === 1) {
    return `Карточка «Вариант №${nums[0]}» ниже с жёлтой рамкой. ${badges}`;
  }
  const list = nums.map((n) => `№${n}`).join(", ");
  return `Карточки ${list} ниже с жёлтой рамкой. ${badges}`;
}

/** One-line scan summary of axes that failed (teacher-facing). */
export function formatFailingAxesSummary(
  judges: VariantJudgeResults,
): string | null {
  if (
    isDraftVariant(judges) ||
    !judges.structural ||
    !judges.difficulty ||
    !judges.semantic
  ) {
    return null;
  }
  const parts: string[] = [];
  if (!judges.structural.pass) {
    parts.push("структура не совпадает с эталоном");
  }
  if (!judges.difficulty.pass) {
    const d = judges.difficulty.delta_estimate;
    if (d > 0) parts.push(`сложнее эталона (+${d})`);
    else if (d < 0) parts.push(`проще эталона (${d})`);
    else parts.push("сложность на грани допуска");
  }
  if (!judges.semantic.pass) {
    parts.push(`мало отличий от эталона (${judges.semantic.score}/10)`);
  }
  if (parts.length > 0) {
    return `Почему отмечено: ${parts.join("; ")}`;
  }
  const firstReason = judges.reasons?.find((r) => r.trim());
  return firstReason ?? null;
}
