"use client";

import { HelpUiDemo } from "@/components/help/help-ui-demo";
import { ReferenceAnalysisPanel } from "@/components/tasks/reference-analysis-panel";

export function ReferenceAnalysisDemo() {
  return (
    <HelpUiDemo
      title="Анализ эталона (до генерации)"
      caption="Необязательно, но полезно: система подскажет, что можно менять в вариантах, а что лучше не трогать."
    >
      <ReferenceAnalysisPanel
        profile={null}
        loading={false}
        error={null}
        onAnalyze={() => {}}
        analyzeDisabled
      />
    </HelpUiDemo>
  );
}
