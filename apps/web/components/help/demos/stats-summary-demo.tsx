"use client";

import { HelpUiDemo } from "@/components/help/help-ui-demo";
import { ProductIcon } from "@/components/icons/product-icon";

function MiniMetric({
  icon,
  label,
  value,
}: {
  icon: "clipboard-list" | "sparkles";
  label: string;
  value: string;
}) {
  return (
    <div className="flex gap-3 rounded-lg border bg-card p-3">
      <ProductIcon name={icon} size="sm" className="mt-0.5 shrink-0 text-primary" />
      <div>
        <p className="text-xs font-medium text-foreground">{label}</p>
        <p className="text-lg font-semibold tabular-nums">{value}</p>
      </div>
    </div>
  );
}

/** Preview of the teacher-friendly stats layout (sample numbers). */
export function StatsSummaryDemo() {
  return (
    <HelpUiDemo
      title="Как выглядит страница «Статистика»"
      caption="Пример. В аккаунте — ваши реальные цифры и подсказки под каждым показателем."
    >
      <div className="space-y-3 rounded-lg border border-border bg-muted/20 p-3 text-sm text-muted-foreground">
        У вас 12 учебных заданий и 8 раз успешно собирали варианты.
      </div>
      <div className="mt-3 grid gap-2 sm:grid-cols-2">
        <MiniMetric icon="clipboard-list" label="Учебных заданий" value="12" />
        <MiniMetric icon="sparkles" label="Успешных генераций" value="8" />
      </div>
    </HelpUiDemo>
  );
}
