"use client";

import * as React from "react";
import Link from "next/link";

import { useAuthGuard } from "@/components/auth/use-auth-guard";
import { AppPage, AppPageContainer } from "@/components/layout/app-page";
import {
  stats as statsApi,
  type StatsSummary,
  type SubjectMetricRow,
} from "@/lib/api-client";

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

export default function StatsPage() {
  const authState = useAuthGuard();
  const [data, setData] = React.useState<StatsSummary | null>(null);
  const [subjectRows, setSubjectRows] = React.useState<SubjectMetricRow[]>([]);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    if (authState.kind !== "authed") return;
    void Promise.all([statsApi.summary(), statsApi.subjectMetrics()])
      .then(([summary, metrics]) => {
        setData(summary);
        setSubjectRows(metrics.rows);
      })
      .catch(() => setError("Не удалось загрузить статистику"));
  }, [authState]);

  if (authState.kind === "loading") {
    return (
      <AppPage>
        <AppPageContainer>Загрузка…</AppPageContainer>
      </AppPage>
    );
  }

  const keepPct =
    data?.avg_keep_rate != null
      ? `${Math.round(data.avg_keep_rate * 100)}%`
      : "—";

  return (
    <AppPage>
      <AppPageContainer className="space-y-6">
        <header className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="text-2xl font-semibold">Статистика</h1>
            <p className="mt-1 text-sm text-muted-foreground">
              Сводка по вашим заданиям, генерациям и экспортам
            </p>
          </div>
          <div className="flex flex-wrap gap-4 text-sm">
            <Link href="/help" className="text-primary hover:underline">
              Справка
            </Link>
            <Link href="/library" className="text-primary hover:underline">
              Библиотека
            </Link>
          </div>
        </header>
        {error ? (
          <p className="text-sm text-destructive" role="alert">
            {error}
          </p>
        ) : data ? (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <StatCard label="Заданий" value={String(data.tasks_count)} />
            <StatCard
              label="Комплектов вариантов"
              value={String(data.variant_sets_count)}
            />
            <StatCard
              label="Успешных генераций"
              value={String(data.generations_completed)}
            />
            <StatCard label="Экспортов" value={String(data.exports_count)} />
            <StatCard
              label="Средний keep-rate"
              value={keepPct}
              hint="По последним 50 генерациям"
            />
            <StatCard
              label="Вызовов LLM"
              value={String(data.total_llm_calls)}
              hint="Сумма по завершённым job"
            />
          </div>
        ) : (
          <p className="text-sm text-muted-foreground">Загрузка…</p>
        )}
        {data && subjectRows.length > 0 ? (
          <section className="space-y-3">
            <div>
              <h2 className="text-lg font-semibold">Генерации по предметам</h2>
              <p className="mt-1 text-sm text-muted-foreground">
                Счётчики с момента последнего перезапуска API (для отладки и
                мониторинга бета-предметов).
              </p>
            </div>
            <div className="overflow-x-auto rounded-lg border">
              <table className="w-full min-w-[640px] text-left text-sm">
                <thead className="border-b bg-muted/40 text-xs uppercase tracking-wide text-muted-foreground">
                  <tr>
                    <th className="px-3 py-2 font-medium">Предмет</th>
                    <th className="px-3 py-2 font-medium">Семья</th>
                    <th className="px-3 py-2 font-medium tabular-nums">OK</th>
                    <th className="px-3 py-2 font-medium tabular-nums">Частично</th>
                    <th className="px-3 py-2 font-medium tabular-nums">Ошибки</th>
                    <th className="px-3 py-2 font-medium tabular-nums">Repair</th>
                    <th className="px-3 py-2 font-medium tabular-nums">Успех</th>
                  </tr>
                </thead>
                <tbody>
                  {subjectRows.map((row) => (
                    <tr key={`${row.subject_slug}-${row.method_family}`} className="border-b last:border-0">
                      <td className="px-3 py-2 font-medium">{row.subject_slug}</td>
                      <td className="px-3 py-2 text-muted-foreground">
                        {row.method_family}
                      </td>
                      <td className="px-3 py-2 tabular-nums">{row.generations_ok}</td>
                      <td className="px-3 py-2 tabular-nums">
                        {row.generations_partial}
                      </td>
                      <td className="px-3 py-2 tabular-nums">
                        {row.generations_failed}
                      </td>
                      <td className="px-3 py-2 tabular-nums">{row.repair_total}</td>
                      <td className="px-3 py-2 tabular-nums">
                        {row.success_rate != null
                          ? `${Math.round(row.success_rate * 100)}%`
                          : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        ) : null}
      </AppPageContainer>
    </AppPage>
  );
}
