/** Mirrors apps/api/pipeline/progress.py — keep in sync. */

export const PIPELINE_STEPS = [
  "analyze",
  "generate",
  "variants_draft",
  "judge",
  "profile_check",
] as const;

export type PipelineStepId = (typeof PIPELINE_STEPS)[number];

export const PIPELINE_STEP_LABELS: Record<string, string> = {
  analyze: "Анализ задания",
  generate: "Генерация вариантов",
  variants_draft: "Черновики готовы",
  judge: "Проверка судьями",
  profile_check: "Профиль сложности",
  repair: "Исправление",
  save: "Сохранение",
  regenerate: "Перегенерация",
};

export const PIPELINE_STEP_ACTIVE_LABELS: Record<string, string> = {
  analyze: "Анализирую задание…",
  generate: "Генерирую варианты…",
  variants_draft: "Проверяю качество вариантов…",
  judge: "Проверяю судьями…",
  profile_check: "Сверяю профиль сложности…",
  repair: "Исправляю варианты…",
  save: "Сохраняю результат…",
  regenerate: "Перегенерация…",
};

const ALL_ORDERED = [
  ...PIPELINE_STEPS,
  "repair",
  "save",
  "regenerate",
] as const;

export function stepLabel(step: string | null | undefined): string | null {
  if (!step) return null;
  return (
    PIPELINE_STEP_ACTIVE_LABELS[step] ??
    PIPELINE_STEP_LABELS[step] ??
    step
  );
}

export function completedStepKeysBefore(step: string): string[] {
  const idx = ALL_ORDERED.indexOf(step as (typeof ALL_ORDERED)[number]);
  if (idx <= 0) return [];
  return [...ALL_ORDERED.slice(0, idx)];
}

export function applyJobStep(stepKey: string | null | undefined): {
  currentStepKey: string | null;
  currentStep: string | null;
  completedStepKeys: string[];
} {
  if (!stepKey) {
    return {
      currentStepKey: null,
      currentStep: null,
      completedStepKeys: [],
    };
  }
  const completedStepKeys = completedStepKeysBefore(stepKey);
  if (
    stepKey === "repair" ||
    stepKey === "save" ||
    stepKey === "regenerate"
  ) {
    return {
      currentStepKey: stepKey,
      currentStep: stepLabel(stepKey),
      completedStepKeys: [...PIPELINE_STEPS],
    };
  }
  return {
    currentStepKey: stepKey,
    currentStep: stepLabel(stepKey),
    completedStepKeys,
  };
}
