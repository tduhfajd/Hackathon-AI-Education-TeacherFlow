"use client";

import * as React from "react";

import { useAuthGuard } from "@/components/auth/use-auth-guard";
import { AppPage, AppPageContainer } from "@/components/layout/app-page";
import { AppShellHeader } from "@/components/layout/app-shell-header";
import { AppShellNav } from "@/components/layout/app-shell-nav";
import { TeacherStatsDashboard } from "@/components/stats/teacher-stats-dashboard";
import { stats as statsApi, type StatsSummary } from "@/lib/api-client";

export default function StatsPage() {
  const authState = useAuthGuard();
  const [data, setData] = React.useState<StatsSummary | null>(null);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    if (authState.kind !== "authed") return;
    void statsApi
      .summary()
      .then(setData)
      .catch(() => setError("Не удалось загрузить статистику. Попробуйте обновить страницу."));
  }, [authState]);

  if (authState.kind === "loading") {
    return (
      <AppPage className="flex items-center justify-center text-muted-foreground">
        Загрузка…
      </AppPage>
    );
  }
  if (authState.kind === "unauthed") return null;

  return (
    <AppPage>
      <AppPageContainer>
        <AppShellHeader
          title="Статистика"
          subtitle="Простая сводка: что вы уже подготовили в TeacherFlow"
        >
          <AppShellNav />
        </AppShellHeader>

        {error ? (
          <p className="mt-8 text-sm text-destructive" role="alert">
            {error}
          </p>
        ) : data ? (
          <TeacherStatsDashboard data={data} />
        ) : (
          <p className="mt-8 text-sm text-muted-foreground">Загрузка…</p>
        )}
      </AppPageContainer>
    </AppPage>
  );
}
