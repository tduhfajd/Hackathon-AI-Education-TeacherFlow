"use client";

import { HelpUiDemo } from "@/components/help/help-ui-demo";
import { NumberRangePicker } from "@/components/variants/number-range-picker";

export function NumberRangeDemo() {
  return (
    <HelpUiDemo
      title="Ограничить диапазон чисел"
      caption="Пример для 5–6 класса: целые от 1 до 20 — варианты не «улетят» в сотни."
    >
      <NumberRangePicker
        value={{ kind: "int", min: 1, max: 20 }}
        onChange={() => {}}
        disabled
      />
    </HelpUiDemo>
  );
}
