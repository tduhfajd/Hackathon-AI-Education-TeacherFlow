import type { VariantJudgeResults } from "@/lib/api-client";

/** Demo data for help articles — not used in production API paths. */
export const HELP_MOCK_JUDGES_OK: VariantJudgeResults = {
  decision: "keep",
  pass_count: 3,
  structural: {
    pass: true,
    missing_invariants: [],
    extras: [],
    score: 9,
    reasoning: "",
  },
  difficulty: {
    pass: true,
    delta_estimate: 0,
    score: 9,
    reasoning: "",
  },
  semantic: {
    pass: true,
    duplicate_pairs: [],
    answer_collisions: [],
    trivial_copies: [],
    score: 8,
    reasoning: "",
  },
};

export const HELP_MOCK_JUDGES_WARN: VariantJudgeResults = {
  decision: "warn",
  pass_count: 2,
  reasons: ["Сложность чуть выше эталона"],
  structural: {
    pass: true,
    missing_invariants: [],
    extras: [],
    score: 8,
    reasoning: "",
  },
  difficulty: {
    pass: false,
    delta_estimate: 1,
    score: 6,
    reasoning: "",
  },
  semantic: {
    pass: true,
    duplicate_pairs: [],
    answer_collisions: [],
    trivial_copies: [],
    score: 7,
    reasoning: "",
  },
};
