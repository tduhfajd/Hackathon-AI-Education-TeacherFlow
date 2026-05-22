import type { VariationType } from "@/lib/api-client";
import type { ProductIconName } from "@/lib/product-icons";

export type VariationStrategyMeta = {
  label: string;
  hint: string;
  icon: ProductIconName;
};

/** Teacher-facing copy — aligned with apps/api/pipeline/variation_types.py */
export const VARIATION_STRATEGIES: Record<VariationType, VariationStrategyMeta> = {
  numbers: {
    label: "Числа",
    hint: "Другие числа и ответ, тот же тип задачи и порядок величин",
    icon: "hash",
  },
  context: {
    label: "Контекст",
    hint: "Другой сюжет (имена, предметы), те же шаги решения",
    icon: "book-open",
  },
  synonyms: {
    label: "Синонимы",
    hint: "Перефразировать формулировку, сохранить смысл и термины",
    icon: "replace",
  },
};
