"use client";

import * as React from "react";

import { HelpUiDemo } from "@/components/help/help-ui-demo";
import { VariationPresets } from "@/components/variants/variation-presets";
import type { VariationType } from "@/lib/api-client";

export function VariationPresetsDemo() {
  const [value, setValue] = React.useState<VariationType[]>(["numbers"]);

  return (
    <HelpUiDemo
      title="Быстрые пресеты"
      caption="Один клик — готовый набор стратегий. Можно донастроить чекбоксами ниже."
    >
      <VariationPresets value={value} onChange={setValue} disabled />
    </HelpUiDemo>
  );
}
