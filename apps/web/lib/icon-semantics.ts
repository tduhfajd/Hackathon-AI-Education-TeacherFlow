import type { VariationType } from "@/lib/api-client";
import type { ProductIconName } from "@/lib/product-icons";

/** Slide 4 — сценарии пользователей. */
export const SCENARIO_ICONS = {
  classControl: "users",
  englishGrammar: "languages",
  tutor: "user-round",
  retake: "refresh-cw",
} as const satisfies Record<string, ProductIconName>;

export const SUBJECT_ICONS: Record<string, ProductIconName> = {
  math: "sigma",
  english: "languages",
  russian_language: "book-open",
  literature: "book-open",
  history: "book-open",
  physics: "calculator",
  chemistry: "sparkles",
  biology: "book-open",
  informatics: "calculator",
};

export const VARIATION_ICONS: Record<VariationType, ProductIconName> = {
  numbers: "hash",
  context: "book-open",
  synonyms: "replace",
  order: "layout-grid",
  units_names: "user-round",
  step_reorder: "git-compare",
};

export const JUDGE_ICONS = {
  structural: "shield-check",
  difficulty: "scale",
  semantic: "scan-search",
} as const satisfies Record<string, ProductIconName>;
