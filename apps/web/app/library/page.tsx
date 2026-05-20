"use client";

import * as React from "react";
import Link from "next/link";

import { LogoutButton, useAuthGuard } from "@/components/auth/use-auth-guard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ApiError, library as libraryApi, type Task } from "@/lib/api-client";

const SUBJECT_LABEL: Record<string, string> = {
  math: "Математика",
  english: "Английский",
};

export default function LibraryPage() {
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
          <h1 className="text-3xl font-bold tracking-tight">Библиотека</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Поиск по названию · закреплённые сверху
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Link href="/dashboard">
            <Button variant="ghost" size="sm">
              Рабочий стол
            </Button>
          </Link>
          <LogoutButton />
        </div>
      </header>

      <LibraryBody />
    </main>
  );
}

function LibraryBody() {
  const [query, setQuery] = React.useState("");
  const [items, setItems] = React.useState<Task[] | null>(null);
  const [error, setError] = React.useState<string | null>(null);

  const load = React.useCallback(async (q: string) => {
    setError(null);
    try {
      const list = await libraryApi.list(q.trim() || undefined);
      setItems(list);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.message
          : "Не удалось загрузить библиотеку.";
      setError(msg);
      setItems([]);
    }
  }, []);

  React.useEffect(() => {
    const handle = window.setTimeout(() => {
      void load(query);
    }, 300);
    return () => window.clearTimeout(handle);
  }, [query, load]);

  const togglePin = async (task: Task) => {
    try {
      const updated = await libraryApi.setPinned(task.id, !task.pinned);
      setItems((prev) =>
        prev
          ? prev
              .map((t) => (t.id === updated.id ? updated : t))
              .sort((a, b) => {
                if (a.pinned !== b.pinned) return a.pinned ? -1 : 1;
                return (
                  new Date(b.created_at).getTime() -
                  new Date(a.created_at).getTime()
                );
              })
          : prev
      );
    } catch {
      /* keep UI stable */
    }
  };

  return (
    <section className="mt-8 space-y-4">
      <Input
        type="search"
        placeholder="Поиск по названию…"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        aria-label="Поиск по названию"
      />

      {error ? (
        <p
          role="alert"
          className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive"
        >
          {error}
        </p>
      ) : null}

      {items === null ? (
        <p className="text-sm text-muted-foreground">Загрузка…</p>
      ) : items.length === 0 ? (
        <div className="rounded-lg border border-dashed bg-muted/20 p-8 text-center text-sm text-muted-foreground">
          {query.trim()
            ? "Ничего не найдено. Попробуйте другое название."
            : "Заданий пока нет — создайте первое на рабочем столе."}
        </div>
      ) : (
        <ul className="divide-y rounded-lg border bg-card">
          {items.map((task) => (
            <li key={task.id} className="flex items-stretch gap-2">
              <button
                type="button"
                className="px-4 py-4 text-lg leading-none text-muted-foreground hover:text-foreground"
                aria-label={task.pinned ? "Открепить" : "Закрепить"}
                onClick={() => void togglePin(task)}
              >
                {task.pinned ? "★" : "☆"}
              </button>
              <Link
                href={`/tasks/${task.id}`}
                className="flex min-w-0 flex-1 items-center justify-between gap-4 py-4 pr-5 transition-colors hover:bg-accent/50"
              >
                <div className="min-w-0 flex-1">
                  <p className="truncate font-medium">{task.title}</p>
                  <p className="mt-1 truncate text-xs text-muted-foreground">
                    {task.original_text}
                  </p>
                </div>
                <span className="shrink-0 rounded-full bg-secondary px-2 py-0.5 text-xs text-secondary-foreground">
                  {SUBJECT_LABEL[task.subject] ?? task.subject}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
