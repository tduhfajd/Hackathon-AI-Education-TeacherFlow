import { describe, expect, it } from "vitest";

import type { VariantSet } from "@/lib/api-client";
import { variantSetQualityMode } from "@/lib/quality-mode";

describe("variantSetQualityMode", () => {
  it("uses API field when present", () => {
    const set = {
      quality_mode: "fast" as const,
      variants: [],
    } satisfies Pick<VariantSet, "quality_mode" | "variants">;
    expect(variantSetQualityMode(set)).toBe("fast");
  });

  it("infers fast from deterministic judge_sources", () => {
    const set = {
      variants: [
        {
          idx: 0,
          judge_results_json: {
            decision: "keep",
            judge_sources: {
              structural: "deterministic",
              difficulty: "deterministic",
              semantic: "deterministic",
            },
          },
        },
      ],
    } as Pick<VariantSet, "quality_mode" | "variants">;
    expect(variantSetQualityMode(set)).toBe("fast");
  });
});
