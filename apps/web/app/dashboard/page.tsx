"use client";

import * as React from "react";
import { LogoutButton, useAuthGuard } from "@/components/auth/use-auth-guard";
import {
  AppShellHeader,
  NavLinkButton,
} from "@/components/layout/app-shell-header";
import { TaskCreateForm } from "@/components/tasks/task-create-form";
import { TaskList } from "@/components/tasks/task-list";
import { ProductIcon } from "@/components/icons/product-icon";
import { Button } from "@/components/ui/button";
import { ApiError, tasks as tasksApi, type Task } from "@/lib/api-client";

export default function DashboardPage() {
  const state = useAuthGuard();

  if (state.kind === "loading") {
    return (
      <main className="flex min-h-screen items-center justify-center text-muted-foreground">
        Загрузка…
      </main>
    );
  }
  if (state.kind === "unauthed") return null;

  return (
    <main className="container mx-auto max-w-4xl px-6 py-10">
      <AppShellHeader
        title="Рабочий стол"
        subtitle={state.user.email}
      >
        <NavLinkButton href="/library" label="Библиотека" icon="library" />
        <LogoutButton />
      </AppShellHeader>

      <DashboardBody />
    </main>
  );
}

function DashboardBody() {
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
        <TaskCreateForm
          onCancel={() => setCreating(false)}
          onCreated={() => {
            setCreating(false);
            void reload();
          }}
        />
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
        <TaskList tasks={items} />
      )}
    </section>
  );
}
