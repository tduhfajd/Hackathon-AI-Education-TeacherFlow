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

/**
 * Two profiles count as "the same level" on an axis when their normalized
 * positions differ by less than this. 0.08 ≈ one ordinal step on the longest
 * scale, so it means "same bucket" for categorical axes and "±1 step" for `steps`.
 */
export const AXIS_TOLERANCE = 0.08;

/** Plain-language meaning of each axis, shown next to its name. */
export const AXIS_HINTS: Record<FingerprintAxisId, string> = {
  steps: "число шагов решения",
  bloom_level: "уровень мышления",
  lexical_complexity: "сложность формулировок",
  answer_form: "тип ответа",
  numeric_range_class: "диапазон чисел",
  cefr_level: "уровень языка",
};

const BLOOM_SHORT: Record<string, string> = {
  remember: "Вспоминание",
  understand: "Понимание",
  apply: "Применение",
  analyze: "Анализ",
  evaluate: "Оценка",
  create: "Создание",
};

const ANSWER_FORM_SHORT: Record<string, string> = {
  число: "Число",
  выражение: "Выражение",
  список: "Список",
  текст: "Текст",
  выбор: "Выбор",
};

const NUMERIC_SHORT: Record<string, string> = {
  int_0_10: "Целые 0–10",
  int_0_100: "Целые 0–100",
  int_100_1000: "Целые 100–1000",
  fractions: "Дроби",
  decimals: "Десятичные",
  negative: "Отрицательные",
  mixed: "Смешанные",
};

const LEXICAL_SHORT: Record<string, string> = {
  A1: "Простая",
  A2: "Стандартная",
  B1: "Стандартная",
  B2: "Развёрнутая",
  C1: "Сложная",
};

function ruSteps(n: number): string {
  const mod10 = n % 10;
  const mod100 = n % 100;
  let word = "шагов";
  if (mod10 === 1 && mod100 !== 11) word = "шаг";
  else if (mod10 >= 2 && mod10 <= 4 && (mod100 < 10 || mod100 >= 20)) word = "шага";
  return `${n} ${word}`;
}

/** Short, teacher-readable value of a profile on a given axis (e.g. "Применение"). */
export function axisValueLabel(
  axisId: FingerprintAxisId,
  profile: AnalyzerProfile | null,
): string {
  if (!profile) return "—";
  switch (axisId) {
    case "steps":
      return profile.steps != null ? ruSteps(profile.steps) : "—";
    case "bloom_level":
      return profile.bloom_level
        ? (BLOOM_SHORT[profile.bloom_level] ?? profile.bloom_level)
        : "—";
    case "lexical_complexity":
      if (!profile.lexical_complexity) return "—";
      return profile.subject === "english"
        ? profile.lexical_complexity
        : (LEXICAL_SHORT[profile.lexical_complexity] ?? profile.lexical_complexity);
    case "answer_form":
      return profile.answer_form
        ? (ANSWER_FORM_SHORT[profile.answer_form] ?? profile.answer_form)
        : "—";
    case "numeric_range_class":
      return profile.numeric_range_class
        ? (NUMERIC_SHORT[profile.numeric_range_class] ?? profile.numeric_range_class)
        : "—";
    case "cefr_level":
      return profile.cefr_level ?? "—";
    default:
      return "—";
  }
}
