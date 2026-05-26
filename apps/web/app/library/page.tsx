"use client";

import * as React from "react";
import Link from "next/link";

import { LogoutButton, useAuthGuard } from "@/components/auth/use-auth-guard";
import { AppPage, AppPageContainer } from "@/components/layout/app-page";
import {
  AppShellHeader,
  HelpNavLinkButton,
  NavLinkButton,
} from "@/components/layout/app-shell-header";
import { DeleteTaskButton } from "@/components/tasks/delete-task-button";
import { EditableTaskTitle } from "@/components/tasks/editable-task-title";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { ApiError, library as libraryApi, type Task } from "@/lib/api-client";
import { resolveSubjectLabel } from "@/lib/subject-catalog-ui";
import { BeginnerHint } from "@/components/beginner-mode/beginner-hint";
import { BeginnerModeToggle } from "@/components/beginner-mode/beginner-mode-toggle";
import { useSubjectCatalog } from "@/lib/use-subject-catalog";

export default function LibraryPage() {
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
          title="Библиотека"
          subtitle="Поиск · предмет · тема · закреплённые сверху"
        >
          <BeginnerModeToggle compact />
          <HelpNavLinkButton />
          <NavLinkButton
            href="/dashboard"
            label="Рабочий стол"
            icon="clipboard-list"
          />
          <NavLinkButton href="/classes" label="Классы" icon="users" />
          <LogoutButton />
        </AppShellHeader>

        <LibraryBody />
      </AppPageContainer>
    </AppPage>
  );
}

function sortLibraryItems(items: Task[]): Task[] {
  return [...items].sort((a, b) => {
    if (a.pinned !== b.pinned) return a.pinned ? -1 : 1;
    return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
  });
}

function LibraryBody() {
  const { subjects: catalogSubjects, labels: subjectLabels, loading: catalogLoading } =
    useSubjectCatalog();
  const [query, setQuery] = React.useState("");
  const [subjectFilter, setSubjectFilter] = React.useState("");
  const [tagFilter, setTagFilter] = React.useState("");
  const [items, setItems] = React.useState<Task[] | null>(null);
  const [error, setError] = React.useState<string | null>(null);

  const load = React.useCallback(async () => {
    setError(null);
    try {
      const list = await libraryApi.list({
        q: query.trim() || undefined,
        subject: subjectFilter || undefined,
        tag: tagFilter.trim() || undefined,
      });
      setItems(sortLibraryItems(list));
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.message
          : "Не удалось загрузить библиотеку.";
      setError(msg);
      setItems([]);
    }
  }, [query, subjectFilter, tagFilter]);

  React.useEffect(() => {
    const handle = window.setTimeout(() => {
      void load();
    }, 300);
    return () => window.clearTimeout(handle);
  }, [load]);

  const togglePin = async (task: Task) => {
    try {
      const updated = await libraryApi.setPinned(task.id, !task.pinned);
      setItems((prev) =>
        prev ? sortLibraryItems(prev.map((t) => (t.id === updated.id ? updated : t))) : prev
      );
    } catch {
      /* keep UI stable */
    }
  };

  const handleTaskUpdated = (updated: Task) => {
    setItems((prev) =>
      prev ? sortLibraryItems(prev.map((t) => (t.id === updated.id ? updated : t))) : prev
    );
  };

  const handleTaskDeleted = (taskId: number) => {
    setItems((prev) => (prev ? prev.filter((t) => t.id !== taskId) : prev));
  };

  return (
    <BeginnerHint hintId="library">
    <section className="mt-8 space-y-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:items-end">
        <Input
          type="search"
          placeholder="Поиск по названию…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          aria-label="Поиск по названию"
          className="sm:min-w-[14rem] sm:flex-1"
        />
        <div className="space-y-1">
          <label htmlFor="lib_subject" className="text-xs text-muted-foreground">
            Предмет
          </label>
          <Select
            id="lib_subject"
            value={subjectFilter}
            onChange={(e) => setSubjectFilter(e.target.value)}
            disabled={catalogLoading}
            className="h-9 min-w-[10rem]"
          >
            <option value="">Все предметы</option>
            {catalogSubjects.map((s) => (
              <option key={s.slug} value={s.slug}>
                {s.label}
              </option>
            ))}
          </Select>
        </div>
        <div className="space-y-1 sm:min-w-[12rem] sm:flex-1">
          <label htmlFor="lib_tag" className="text-xs text-muted-foreground">
            Тема (тег)
          </label>
          <Input
            id="lib_tag"
            type="search"
            placeholder="Например: дроби"
            value={tagFilter}
            onChange={(e) => setTagFilter(e.target.value)}
          />
        </div>
      </div>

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
          {query.trim() || subjectFilter || tagFilter.trim()
            ? "Ничего не найдено. Измените фильтры или название."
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
              <div className="flex min-w-0 flex-1 items-center justify-between gap-4 py-4 pr-2">
                <div className="min-w-0 flex-1 space-y-1">
                  <EditableTaskTitle
                    task={task}
                    onUpdated={handleTaskUpdated}
                    className="block text-base"
                  />
                  <Link
                    href={`/tasks/${task.id}`}
                    className="block truncate text-xs text-muted-foreground hover:text-foreground hover:underline"
                  >
                    {task.original_text}
                  </Link>
                </div>
                <div className="flex shrink-0 items-center gap-2">
                  <div className="flex flex-col items-end gap-1">
                    <span className="rounded-full bg-secondary px-2 py-0.5 text-xs text-secondary-foreground">
                      {resolveSubjectLabel(task.subject, subjectLabels)}
                    </span>
                    {task.tags.length > 0 ? (
                      <span className="max-w-[8rem] truncate text-[10px] text-muted-foreground">
                        {task.tags.join(" · ")}
                      </span>
                    ) : null}
                  </div>
                  <Link
                    href={`/tasks/${task.id}`}
                    className="inline-flex h-9 items-center rounded-md border border-input bg-background px-3 text-sm font-medium hover:bg-accent hover:text-accent-foreground"
                  >
                    Открыть
                  </Link>
                  <DeleteTaskButton
                    taskId={task.id}
                    taskTitle={task.title}
                    onDeleted={() => handleTaskDeleted(task.id)}
                  />
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
    </BeginnerHint>
  );
}
