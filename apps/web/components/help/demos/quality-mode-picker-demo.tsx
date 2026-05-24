"use client";

import { HelpUiDemo } from "@/components/help/help-ui-demo";
import { QualityModePicker } from "@/components/variants/quality-mode-picker";

/** Frozen demo of the quality mode control from the task page. */
export function QualityModePickerDemo() {
  return (
    <HelpUiDemo
      title="Режим проверки (как на странице задания)"
      caption="Так выглядит блок перед кнопкой «Сгенерировать». Полный режим дольше, но строже проверяет варианты."
    >
      <QualityModePicker value="full" onChange={() => {}} disabled />
    </HelpUiDemo>
  );
}
