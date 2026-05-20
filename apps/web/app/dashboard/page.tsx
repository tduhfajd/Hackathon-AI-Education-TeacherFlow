"use client";

import * as React from "react";
import Link from "next/link";

import { LogoutButton, useAuthGuard } from "@/components/auth/use-auth-guard";
import { TaskCreateForm } from "@/components/tasks/task-create-form";
import { TaskList } from "@/components/tasks/task-list";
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
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Рабочий стол</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {state.user.email}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Link href="/library">
            <Button variant="ghost" size="sm">
              Библиотека
            </Button>
          </Link>
          <LogoutButton />
        </div>
      </header>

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
          <Button onClick={() => setCreating(true)}>+ Новое задание</Button>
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
