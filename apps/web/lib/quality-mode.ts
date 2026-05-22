import type { QualityMode, VariantJudgeResults, VariantSet } from "@/lib/api-client";

type JudgeSourcesPayload = {
  structural?: string;
  difficulty?: string;
  semantic?: string;
};

export function variantSetQualityMode(
  variantSet: Pick<VariantSet, "quality_mode" | "variants">,
): QualityMode {
  if (variantSet.quality_mode === "fast" || variantSet.quality_mode === "full") {
    return variantSet.quality_mode;
  }
  const sources = firstJudgeSources(variantSet.variants);
  if (
    sources?.structural === "deterministic" &&
    sources?.difficulty === "deterministic" &&
    sources?.semantic === "deterministic"
  ) {
    return "fast";
  }
  return "full";
}

export function isFastQualityMode(mode: QualityMode): boolean {
  return mode === "fast";
}

function firstJudgeSources(
  variants: Pick<VariantSet["variants"][number], "judge_results_json">[],
): JudgeSourcesPayload | null {
  const raw = variants[0]?.judge_results_json as
    | (VariantJudgeResults & { judge_sources?: JudgeSourcesPayload })
    | null;
  return raw?.judge_sources ?? null;
}
