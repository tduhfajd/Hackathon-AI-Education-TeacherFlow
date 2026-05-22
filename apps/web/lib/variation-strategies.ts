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
  order: {
    label: "Порядок условий",
    hint: "Те же смысловые блоки, другая последовательность в тексте",
    icon: "layout-grid",
  },
  units_names: {
    label: "Имена и единицы",
    hint: "Другие имена, предметы, единицы измерения — структура та же",
    icon: "user-round",
  },
  step_reorder: {
    label: "Порядок шагов",
    hint: "Переупорядочить шаги в формулировке без новых действий",
    icon: "git-compare",
  },
};
