"use client";

import * as React from "react";

import { useAuthGuard } from "@/components/auth/use-auth-guard";
import { AppPage, AppPageContainer } from "@/components/layout/app-page";
import { AppShellHeader } from "@/components/layout/app-shell-header";
import { AppShellNav } from "@/components/layout/app-shell-nav";
import { MaterialEditModal } from "@/components/methodical/material-edit-modal";
import { MaterialUploadForm } from "@/components/methodical/material-upload-form";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import {
  ApiError,
  methodical as methodicalApi,
  type MethodicalMaterial,
} from "@/lib/api-client";
import { materialTypeLabel, scopeLabel } from "@/lib/methodical-labels";
import { resolveSubjectLabel } from "@/lib/subject-catalog-ui";
import { useSubjectCatalog } from "@/lib/use-subject-catalog";

export default function MethodicalPage() {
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
          title="Методические материалы"
          subtitle="Ориентиры для генерации · проверка соответствия заданий"
        >
          <AppShellNav />
        </AppShellHeader>

        <MethodicalBody />
      </AppPageContainer>
    </AppPage>
  );
}

function MethodicalBody() {
  const { subjects: catalogSubjects, labels: subjectLabels } =
    useSubjectCatalog();
  const [query, setQuery] = React.useState("");
  const [subjectFilter, setSubjectFilter] = React.useState("");
  const [items, setItems] = React.useState<MethodicalMaterial[] | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [editing, setEditing] = React.useState<MethodicalMaterial | null>(null);

  const load = React.useCallback(async () => {
    setError(null);
    try {
      const list = await methodicalApi.list({
        q: query.trim() || undefined,
        subject: subjectFilter || undefined,
      });
      setItems(list);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Не удалось загрузить материалы."
      );
      setItems([]);
    }
  }, [query, subjectFilter]);

  React.useEffect(() => {
    const handle = window.setTimeout(() => {
      void load();
    }, 300);
    return () => window.clearTimeout(handle);
  }, [load]);

  const handleUploaded = (material: MethodicalMaterial) => {
    setItems((prev) => (prev ? [material, ...prev] : [material]));
  };

  const handleSaved = (updated: MethodicalMaterial) => {
    setItems((prev) =>
      prev ? prev.map((m) => (m.id === updated.id ? updated : m)) : prev
    );
  };

  const handleDelete = async (material: MethodicalMaterial) => {
    if (
      !window.confirm(`Удалить материал «${material.title}»? Это действие необратимо.`)
    ) {
      return;
    }
    try {
      await methodicalApi.delete(material.id);
      setItems((prev) => (prev ? prev.filter((m) => m.id !== material.id) : prev));
    } catch {
      /* keep UI stable */
    }
  };

  return (
    <div className="mt-8 grid gap-6 lg:grid-cols-[minmax(0,22rem)_1fr]">
      <Card className="h-fit">
        <CardHeader>
          <CardTitle className="text-lg">Загрузить материал</CardTitle>
        </CardHeader>
        <CardContent>
          <MaterialUploadForm onUploaded={handleUploaded} />
        </CardContent>
      </Card>

      <section className="space-y-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <Input
            type="search"
            placeholder="Поиск по названию или теме…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            aria-label="Поиск материалов"
            className="sm:flex-1"
          />
          <div className="space-y-1">
            <label
              htmlFor="m_subject_filter"
              className="text-xs text-muted-foreground"
            >
              Предмет
            </label>
            <Select
              id="m_subject_filter"
              value={subjectFilter}
              onChange={(e) => setSubjectFilter(e.target.value)}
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
            {query.trim() || subjectFilter
              ? "Ничего не найдено. Измените фильтры."
              : "Материалов пока нет — загрузите первый слева."}
          </div>
        ) : (
          <ul className="space-y-3">
            {items.map((m) => (
              <li
                key={m.id}
                className="rounded-lg border bg-card p-4"
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="min-w-0 flex-1 space-y-1.5">
                    <h3 className="truncate font-medium">{m.title}</h3>
                    <div className="flex flex-wrap items-center gap-1.5 text-xs">
                      <span className="rounded-full bg-secondary px-2 py-0.5 text-secondary-foreground">
                        {materialTypeLabel(m.material_type)}
                      </span>
                      <span className="rounded-full border px-2 py-0.5 text-muted-foreground">
                        {scopeLabel(m.scope)}
                      </span>
                      {m.subject ? (
                        <span className="rounded-full border px-2 py-0.5 text-muted-foreground">
                          {resolveSubjectLabel(m.subject, subjectLabels)}
                          {m.grade_level ? `, ${m.grade_level} кл.` : ""}
                        </span>
                      ) : null}
                      {m.topic_tag ? (
                        <span className="truncate text-muted-foreground">
                          · {m.topic_tag}
                        </span>
                      ) : null}
                    </div>
                    <p className="text-xs text-muted-foreground">
                      {m.char_count.toLocaleString("ru-RU")} символов ·{" "}
                      {m.source_type.toUpperCase()}
                    </p>
                  </div>
                  <div className="flex shrink-0 items-center gap-1.5">
                    {m.has_blob ? (
                      <a
                        href={methodicalApi.downloadPath(m.id)}
                        className="inline-flex h-9 items-center rounded-md border border-input bg-background px-3 text-sm font-medium hover:bg-accent hover:text-accent-foreground"
                      >
                        Скачать
                      </a>
                    ) : null}
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => setEditing(m)}
                    >
                      Изменить
                    </Button>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      className="text-destructive hover:bg-destructive/10"
                      onClick={() => void handleDelete(m)}
                    >
                      Удалить
                    </Button>
                  </div>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      {editing ? (
        <MaterialEditModal
          material={editing}
          onSaved={handleSaved}
          onClose={() => setEditing(null)}
        />
      ) : null}
    </div>
  );
}
