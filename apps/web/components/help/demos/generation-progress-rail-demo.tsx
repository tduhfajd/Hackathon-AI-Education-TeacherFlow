"use client";

import { HelpUiDemo } from "@/components/help/help-ui-demo";
import { GenerationProgressRail } from "@/components/variants/generation-status";

export function GenerationProgressRailDemo() {
  return (
    <HelpUiDemo
      title="Ход генерации"
      caption="Полоска шагов появляется после «Сгенерировать». Карточки могут показаться раньше, чем закончатся все проверки."
    >
      <GenerationProgressRail
        currentStepKey="judge"
        currentStep="Проверяем варианты…"
        completedStepKeys={["analyze", "generate", "variants_draft"]}
        detail={null}
      />
    </HelpUiDemo>
  );
}
