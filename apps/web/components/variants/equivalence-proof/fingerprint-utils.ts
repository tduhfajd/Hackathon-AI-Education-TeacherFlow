import type { AnalyzerProfile } from "@/lib/analyzer-profile-display";

const BLOOM_ORDER = [
  "remember",
  "understand",
  "apply",
  "analyze",
  "evaluate",
  "create",
] as const;

const CEFR_ORDER = ["A1", "A2", "B1", "B2", "C1"] as const;

const ANSWER_FORM_ORDER = ["число", "выражение", "список", "текст", "выбор"] as const;

const NUMERIC_RANGE_ORDER = [
  "int_0_10",
  "int_0_100",
  "int_100_1000",
  "fractions",
  "decimals",
  "negative",
  "mixed",
] as const;

export type FingerprintAxisId =
  | "steps"
  | "bloom_level"
  | "lexical_complexity"
  | "answer_form"
  | "numeric_range_class"
  | "cefr_level";

export interface FingerprintAxis {
  id: FingerprintAxisId;
  label: string;
}

export interface FingerprintSeries {
  key: string;
  label: string;
  isReference: boolean;
  values: number[];
}

function indexOf<T extends string>(order: readonly T[], value: string | undefined): number {
  if (!value) return 0;
  const i = order.indexOf(value as T);
  return i >= 0 ? i / Math.max(order.length - 1, 1) : 0;
}

function normalizeSteps(steps: number | undefined): number {
  if (steps == null) return 0;
  return Math.min(Math.max(steps / 12, 0), 1);
}

export function axesForSubject(subject: string | undefined): FingerprintAxis[] {
  const base: FingerprintAxis[] = [
    { id: "steps", label: "Шаги" },
    { id: "bloom_level", label: "Блум" },
    { id: "lexical_complexity", label: "Лексика" },
    { id: "answer_form", label: "Форма ответа" },
  ];
  if (subject === "english") {
    return [...base, { id: "cefr_level", label: "CEFR" }];
  }
  return [...base, { id: "numeric_range_class", label: "Числа" }];
}

export function normalizeProfileToAxes(
  profile: AnalyzerProfile | null,
  axes: FingerprintAxis[],
): number[] {
  if (!profile) {
    return axes.map(() => 0);
  }
  return axes.map((axis) => {
    switch (axis.id) {
      case "steps":
        return normalizeSteps(profile.steps);
      case "bloom_level":
        return indexOf(BLOOM_ORDER, profile.bloom_level);
      case "lexical_complexity":
        return indexOf(CEFR_ORDER, profile.lexical_complexity);
      case "answer_form":
        return indexOf(ANSWER_FORM_ORDER, profile.answer_form);
      case "numeric_range_class":
        return indexOf(NUMERIC_RANGE_ORDER, profile.numeric_range_class ?? undefined);
      case "cefr_level":
        return indexOf(CEFR_ORDER, profile.cefr_level ?? undefined);
      default:
        return 0;
    }
  });
}
