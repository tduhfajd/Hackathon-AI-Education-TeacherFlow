"use client";

import { AssignToClassButton } from "@/components/classes/assign-class-modal";
import { HelpUiDemo } from "@/components/help/help-ui-demo";

export function AssignClassButtonDemo() {
  return (
    <HelpUiDemo
      title="Раздать классу"
      caption="После генерации на странице задания. Откроется выбор класса и режим раздачи (по одному варианту на ученика)."
    >
      <AssignToClassButton variantSetId={0} />
    </HelpUiDemo>
  );
}
