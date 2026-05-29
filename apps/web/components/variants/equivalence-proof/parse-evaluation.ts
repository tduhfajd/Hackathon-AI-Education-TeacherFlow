import type { VariantSet } from "@/lib/api-client";
import type { AnalyzerProfile } from "@/lib/analyzer-profile-display";

export interface ProofVariant {
  idx: number;
  decision: string;
  deltaEstimate: number | null;
  missingInvariants: string[];
  profile: AnalyzerProfile | null;
  reasons: string[];
}

export interface EvaluationModel {
  referenceProfile: AnalyzerProfile | null;
  subject: string | undefined;
  variants: ProofVariant[];
  answerCollisions: { ids: number[]; answer: string }[];
  duplicatePairs: number[][];
  allAnswersUnique: boolean;
  consensusKeep: number;
  total: number;
}

function asProfile(raw: unknown): AnalyzerProfile | null {
  if (!raw || typeof raw !== "object") return null;
  return raw as AnalyzerProfile;
}

export function parseEvaluation(variantSet: Pick<VariantSet, "variants" | "profile">): EvaluationModel {
  const referenceProfile = asProfile(variantSet.profile);
  const subject = referenceProfile?.subject;

  const variants: ProofVariant[] = variantSet.variants.map((v) => {
    const j = v.judge_results_json;
    return {
      idx: v.idx,
      decision: j?.decision ?? "pending",
      deltaEstimate: j?.difficulty?.delta_estimate ?? null,
      missingInvariants: j?.structural?.missing_invariants ?? [],
      profile: asProfile(j?.profile),
      reasons: j?.reasons ?? [],
    };
  });

  const sem = variantSet.variants[0]?.judge_results_json?.semantic;
  const answerCollisions = sem?.answer_collisions ?? [];
  const duplicatePairs = sem?.duplicate_pairs ?? [];

  const consensusKeep = variants.filter((v) => v.decision === "keep").length;

  return {
    referenceProfile,
    subject,
    variants,
    answerCollisions,
    duplicatePairs,
    allAnswersUnique: answerCollisions.length === 0,
    consensusKeep,
    total: variants.length,
  };
}
