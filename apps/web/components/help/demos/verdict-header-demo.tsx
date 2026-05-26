"use client";

import { HelpUiDemo } from "@/components/help/help-ui-demo";
import { VerdictHeader } from "@/components/variants/verdict-header";
import type { VariantPayload } from "@/lib/api-client";
import {
  HELP_MOCK_JUDGES_OK,
  HELP_MOCK_JUDGES_WARN,
} from "@/lib/help/mock-judges";

const MOCK_VARIANTS: VariantPayload[] = [
  {
    id: 1,
    idx: 0,
    content: "Решите уравнение 3x − 7 = 8.",
    answer: "5",
    judge_results_json: HELP_MOCK_JUDGES_OK,
    is_locked_by_user: false,
  },
  {
    id: 2,
    idx: 1,
    content: "Решите уравнение 2x + 4 = 14.",
    answer: "5",
    judge_results_json: HELP_MOCK_JUDGES_OK,
    is_locked_by_user: false,
  },
  {
    id: 3,
    idx: 2,
    content: "Решите уравнение 5x − 2 = 18.",
    answer: "4",
    judge_results_json: HELP_MOCK_JUDGES_WARN,
    is_locked_by_user: false,
  },
];

export function VerdictHeaderDemo() {
  return (
    <HelpUiDemo
      title="Итог по комплекту"
      caption="Сводка над карточками: сколько вариантов можно отдавать ученикам, сколько стоит просмотреть вручную."
    >
      <VerdictHeader
        variantSet={{
          quality_mode: "full",
          variants: MOCK_VARIANTS,
        }}
      />
    </HelpUiDemo>
  );
}
