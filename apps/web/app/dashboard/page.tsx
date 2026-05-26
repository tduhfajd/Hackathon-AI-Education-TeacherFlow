"use client";

import * as React from "react";
import { LogoutButton, useAuthGuard } from "@/components/auth/use-auth-guard";
import { AppPage, AppPageContainer } from "@/components/layout/app-page";
import {
  AppShellHeader,
  HelpNavLinkButton,
  NavLinkButton,
} from "@/components/layout/app-shell-header";
import { TaskCreateForm } from "@/components/tasks/task-create-form";
import { TaskList } from "@/components/tasks/task-list";
import { ProductIcon } from "@/components/icons/product-icon";
import { Button } from "@/components/ui/button";
import { ApiError, tasks as tasksApi, type Task } from "@/lib/api-client";
import { BeginnerModeToggle } from "@/components/beginner-mode/beginner-mode-toggle";
import { BeginnerHint } from "@/components/beginner-mode/beginner-hint";
import { useSubjectCatalog } from "@/lib/use-subject-catalog";

export default function DashboardPage() {
  const state = useAuthGuard();

  if (state.kind === "loading") {
    return (
      <AppPage className="flex items-center justify-center text-muted-foreground">
        Загрузка…
      </AppPage>
    );
  }
  if (state.kind === "unauthed") return null;

  return (
    <AppPage>
      <AppPageContainer>
        <AppShellHeader
          title="Рабочий стол"
          subtitle={state.user.email}
        >
          <BeginnerModeToggle compact />
          <HelpNavLinkButton />
          <NavLinkButton href="/classes" label="Классы" icon="users" />
          <NavLinkButton href="/library" label="Библиотека" icon="library" />
          <NavLinkButton href="/stats" label="Статистика" icon="sigma" />
          <LogoutButton />
        </AppShellHeader>

        <DashboardBody />
      </AppPageContainer>
    </AppPage>
  );
}

function DashboardBody() {
  const { labels: subjectLabels } = useSubjectCatalog();
  const [items, setItems] = React.useState<Task[] | null>(null);
  const [loadError, setLoadError] = React.useState<string | null>(null);
  const [creating, setCreating] = React.useState(false);

  const reload = React.useCallback(async () => {
    setLoadError(null);
    try {
      const list = await tasksApi.list();
      setItems(list);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.message
          : "Не удалось загрузить список заданий.";
      setLoadError(msg);
      setItems([]);
    }
  }, []);

  React.useEffect(() => {
    void reload();
  }, [reload]);

  return (
    <section className="mt-10 space-y-6">
      {!creating && (
        <div className="flex justify-end">
          <Button onClick={() => setCreating(true)} className="gap-2">
            <ProductIcon name="plus" size="sm" />
            Новое задание
          </Button>
        </div>
      )}

      {creating && (
        <BeginnerHint hintId="task-create">
          <TaskCreateForm
            onCancel={() => setCreating(false)}
            onCreated={() => {
              setCreating(false);
              void reload();
            }}
          />
        </BeginnerHint>
      )}

      {loadError && (
        <p
          role="alert"
          className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive"
        >
          {loadError}
        </p>
      )}

      {items === null ? (
        <p className="text-sm text-muted-foreground">Загрузка заданий…</p>
      ) : (
        <BeginnerHint hintId="task-list">
          <TaskList tasks={items} subjectLabels={subjectLabels} />
        </BeginnerHint>
      )}
    </section>
  );
}
