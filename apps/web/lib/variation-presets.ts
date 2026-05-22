import {
  DEFAULT_VARIATION_TYPES,
  type VariationType,
} from "@/lib/api-client";

export type VariationPresetId = "numbers" | "context" | "full";

export type VariationPreset = {
  id: VariationPresetId;
  label: string;
  hint: string;
  types: VariationType[];
};

/** One-click strategies — maps to checklist §3.3.5 presets. */
export const VARIATION_PRESETS: VariationPreset[] = [
  {
    id: "numbers",
    label: "Только числа",
    hint: "Меняем числа и ответ, сюжет и формулировки эталона сохраняем",
    types: ["numbers"],
  },
  {
    id: "context",
    label: "Только контекст",
    hint: "Другой сюжет при тех же шагах решения",
    types: ["context"],
  },
  {
    id: "full",
    label: "Полная вариация",
    hint: "Числа + контекст + перефразирование",
    types: [...DEFAULT_VARIATION_TYPES],
  },
];

export function presetMatchesSelection(
  preset: VariationPreset,
  selected: VariationType[],
): boolean {
  if (preset.types.length !== selected.length) return false;
  const set = new Set(selected);
  return preset.types.every((t) => set.has(t));
}
