"use client";

import { HelpUiDemo } from "@/components/help/help-ui-demo";

function StatCard({
  label,
  value,
  hint,
}: {
  label: string;
  value: string;
  hint?: string;
}) {
  return (
    <div className="rounded-lg border bg-card p-5">
      <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
        {label}
      </p>
      <p className="mt-2 text-2xl font-semibold tabular-nums">{value}</p>
      {hint ? (
        <p className="mt-1 text-xs text-muted-foreground">{hint}</p>
      ) : null}
    </div>
  );
}

/** Same card grid as /stats (sample numbers). */
export function StatsSummaryDemo() {
  return (
    <HelpUiDemo
      title="Сводка на странице «Статистика»"
      caption="Пример цифр. В аккаунте показываются ваши реальные задания, генерации и экспорты."
    >
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <StatCard label="Заданий" value="12" />
        <StatCard label="Комплектов вариантов" value="9" />
        <StatCard label="Успешных генераций" value="8" />
        <StatCard label="Экспортов" value="5" />
        <StatCard
          label="Средний keep-rate"
          value="87%"
          hint="По последним 50 генерациям"
        />
        <StatCard
          label="Вызовов LLM"
          value="142"
          hint="Сумма по завершённым job"
        />
      </div>
    </HelpUiDemo>
  );
}
