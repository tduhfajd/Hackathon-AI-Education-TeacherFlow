import { describe, expect, it } from "vitest";

import type { VariantSet } from "@/lib/api-client";
import { parseEvaluation } from "./parse-evaluation";

function mockSet(
  overrides: Partial<Pick<VariantSet, "variants" | "profile">> = {},
): Pick<VariantSet, "variants" | "profile"> {
  return {
    profile: {
      subject: "math",
      steps: 3,
      bloom_level: "apply",
      lexical_complexity: "A2",
      answer_form: "число",
      numeric_range_class: "int_0_100",
    },
    variants: [
      {
        id: 1,
        idx: 0,
        content: "a",
        answer: "1",
        judge_results_json: {
          decision: "keep",
          structural: { pass: true, missing_invariants: [], extras: [], score: 10, reasoning: "" },
          difficulty: { pass: true, delta_estimate: 0, score: 10, reasoning: "" },
          semantic: {
            pass: true,
            duplicate_pairs: [],
            answer_collisions: [],
            trivial_copies: [],
            score: 10,
            reasoning: "",
          },
          reasons: [],
          profile: {
            steps: 3,
            bloom_level: "apply",
            lexical_complexity: "A2",
            answer_form: "число",
            numeric_range_class: "int_0_100",
          },
        },
        is_locked_by_user: false,
      },
      {
        id: 2,
        idx: 1,
        content: "b",
        answer: "2",
        judge_results_json: {
          decision: "keep",
          structural: { pass: true, missing_invariants: [], extras: [], score: 10, reasoning: "" },
          difficulty: { pass: true, delta_estimate: 0, score: 10, reasoning: "" },
          semantic: {
            pass: true,
            duplicate_pairs: [],
            answer_collisions: [],
            trivial_copies: [],
            score: 10,
            reasoning: "",
          },
          reasons: [],
          profile: {
            steps: 3,
            bloom_level: "apply",
            lexical_complexity: "A2",
            answer_form: "число",
            numeric_range_class: "int_0_100",
          },
        },
        is_locked_by_user: false,
      },
    ],
    ...overrides,
  };
}

describe("parseEvaluation", () => {
  it("marks all answers unique when no collisions", () => {
    const model = parseEvaluation(mockSet());
    expect(model.allAnswersUnique).toBe(true);
    expect(model.total).toBe(2);
    expect(model.consensusKeep).toBe(2);
  });

  it("detects answer collisions from set-level semantic", () => {
    const base = mockSet();
    const sem = base.variants![0].judge_results_json!.semantic!;
    const withCollision = {
      ...base,
      variants: base.variants!.map((v) => ({
        ...v,
        judge_results_json: {
          ...v.judge_results_json!,
          semantic: {
            ...sem,
            answer_collisions: [{ ids: [0, 1], answer: "42" }],
          },
        },
      })),
    };
    const model = parseEvaluation(withCollision);
    expect(model.allAnswersUnique).toBe(false);
    expect(model.answerCollisions).toHaveLength(1);
  });

  it("handles variant without profile gracefully", () => {
    const base = mockSet();
    const variants = [...base.variants!];
    variants[1] = {
      ...variants[1],
      judge_results_json: {
        ...variants[1].judge_results_json!,
        profile: undefined,
      },
    };
    const model = parseEvaluation({ ...base, variants });
    expect(model.variants[1].profile).toBeNull();
    expect(model.total).toBe(2);
  });
});
