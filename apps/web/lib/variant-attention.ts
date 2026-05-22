import type { VariantJudgeResults, VariantPayload } from "@/lib/api-client";

/** Variant did not get unanimous keep — teacher should review badges / regenerate. */
export function variantNeedsAttention(
  judges: VariantJudgeResults | null | undefined,
): boolean {
  return Boolean(judges && judges.decision !== "keep");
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
    "Внизу карточки: бейдж вердикта и оси (сложность, уникальность); наведите на бейдж или откройте «Подробнее о вердиктах». Можно «Перегенерировать».";

  if (nums.length === total) {
    return `${scroll} ${badges}`;
  }
  if (nums.length === 1) {
    return `Карточка «Вариант №${nums[0]}» ниже с жёлтой рамкой. ${badges}`;
  }
  const list = nums.map((n) => `№${n}`).join(", ");
  return `Карточки ${list} ниже с жёлтой рамкой. ${badges}`;
}
