"use client";

import { HelpUiDemo } from "@/components/help/help-ui-demo";
import { ReferenceAnalysisPanel } from "@/components/tasks/reference-analysis-panel";
import type { AnalyzerProfile } from "@/lib/analyzer-profile-display";

const SAMPLE_PROFILE: AnalyzerProfile = {
  subject: "math",
  steps: 3,
  operations: ["умножение", "деление", "площадь"],
  bloom_level: "apply",
  answer_form: "число",
  numeric_range_class: "int_0_100",
  invariants: [
    "тип фигуры — треугольник",
    "формулировка «найдите площадь»",
    "три стороны в условии",
  ],
};

export function ReferenceAnalysisResultDemo() {
  return (
    <HelpUiDemo
      title="Пример результата анализа"
      caption="Так выглядит панель после кнопки «Проанализировать эталон». Зелёные метки — то, что система старается не менять сама."
    >
      <ReferenceAnalysisPanel
        profile={SAMPLE_PROFILE}
        loading={false}
        error={null}
        onAnalyze={() => {}}
        analyzeDisabled
      />
    </HelpUiDemo>
  );
}
