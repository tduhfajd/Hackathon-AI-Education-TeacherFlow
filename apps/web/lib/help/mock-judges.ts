import type { VariantJudgeResults } from "@/lib/api-client";

const structuralOk = {
  pass: true,
  missing_invariants: [] as string[],
  extras: [] as string[],
  score: 9,
  reasoning: "Структура совпадает с эталоном.",
};

const difficultyOk = {
  pass: true,
  delta_estimate: 0,
  score: 9,
  reasoning: "Сложность в допуске.",
};

const semanticOk = {
  pass: true,
  duplicate_pairs: [] as number[][],
  answer_collisions: [] as { ids: number[]; answer: string }[],
  trivial_copies: [] as number[][],
  score: 9,
  reasoning: "Вариант достаточно отличается от соседних.",
};

/** All three axes pass — green badges in help demos. */
export const HELP_MOCK_JUDGES_OK: VariantJudgeResults = {
  structural: structuralOk,
  difficulty: difficultyOk,
  semantic: semanticOk,
  decision: "keep",
  pass_count: 3,
};

/** One axis on the edge — yellow «проверьте вручную» in help demos. */
export const HELP_MOCK_JUDGES_WARN: VariantJudgeResults = {
  structural: structuralOk,
  difficulty: {
    pass: false,
    delta_estimate: 1,
    score: 6,
    reasoning: "Чуть сложнее эталона.",
  },
  semantic: semanticOk,
  decision: "warn",
  pass_count: 2,
  reasons: ["Сложность на грани допуска"],
};
