"use client";

import * as React from "react";

import { LogoutButton, useAuthGuard } from "@/components/auth/use-auth-guard";
import { AppPage, AppPageContainer } from "@/components/layout/app-page";
import {
  AppShellHeader,
  HelpNavLinkButton,
  NavLinkButton,
} from "@/components/layout/app-shell-header";
import { TeacherStatsDashboard } from "@/components/stats/teacher-stats-dashboard";
import { BeginnerModeToggle } from "@/components/beginner-mode/beginner-mode-toggle";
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
          <BeginnerModeToggle compact />
          <HelpNavLinkButton />
          <NavLinkButton
            href="/dashboard"
            label="Рабочий стол"
            icon="clipboard-list"
          />
          <NavLinkButton href="/library" label="Библиотека" icon="library" />
          <NavLinkButton href="/classes" label="Классы" icon="users" />
          <LogoutButton />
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
