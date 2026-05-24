"use client";

import * as React from "react";

import { HelpUiDemo } from "@/components/help/help-ui-demo";
import { VariationStrategyPicker } from "@/components/variants/variation-strategy-picker";
import type { VariationType } from "@/lib/api-client";

export function VariationStrategyPickerDemo() {
  const [value, setValue] = React.useState<VariationType[]>([
    "numbers",
    "context",
  ]);

  return (
    <HelpUiDemo
      title="Стратегии вариации"
      caption="Должна быть включена хотя бы одна стратегия — иначе кнопка «Сгенерировать» не активна."
    >
      <VariationStrategyPicker value={value} onChange={setValue} disabled />
    </HelpUiDemo>
  );
}
