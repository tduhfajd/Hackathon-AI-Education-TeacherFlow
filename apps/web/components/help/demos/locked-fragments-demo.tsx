"use client";

import { HelpUiDemo } from "@/components/help/help-ui-demo";
import { LockedFragmentsInput } from "@/components/variants/locked-fragments-input";

const SAMPLE_REFERENCE =
  "Найдите площадь треугольника со сторонами 3 см, 4 см и 5 см.";

export function LockedFragmentsDemo() {
  return (
    <HelpUiDemo
      title="Не менять фрагменты условия"
      caption="Пример: закреплена формулировка задания — в каждом варианте останется «Найдите площадь треугольника», меняются только числа."
    >
      <LockedFragmentsInput
        value={["Найдите площадь треугольника"]}
        onChange={() => {}}
        referenceText={SAMPLE_REFERENCE}
        disabled
      />
    </HelpUiDemo>
  );
}
