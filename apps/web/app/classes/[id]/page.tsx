"use client";

import * as React from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";

import { LogoutButton, useAuthGuard } from "@/components/auth/use-auth-guard";
import { AppPage, AppPageContainer } from "@/components/layout/app-page";
import { AppShellHeader } from "@/components/layout/app-shell-header";
import { ProductIcon } from "@/components/icons/product-icon";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import {
  ApiError,
  classes as classesApi,
  type ClassMember,
  type SchoolClass,
} from "@/lib/api-client";

export default function ClassDetailPage() {
  const state = useAuthGuard();
  const params = useParams();
  const classId = Number(params.id);

  if (state.kind === "loading") {
    return (
      <AppPage className="flex items-center justify-center text-muted-foreground">
        Загрузка…
      </AppPage>
    );
  }
  if (state.kind === "unauthed") return null;
  if (!Number.isFinite(classId)) {
    return (
      <AppPage className="flex items-center justify-center text-muted-foreground">
        Неверный адрес класса
      </AppPage>
    );
  }

  return (
    <AppPage>
      <AppPageContainer>
        <ClassDetailBody classId={classId} />
      </AppPageContainer>
    </AppPage>
  );
}

function ClassDetailBody({ classId }: { classId: number }) {
  const router = useRouter();
  const [meta, setMeta] = React.useState<SchoolClass | null>(null);
  const [members, setMembers] = React.useState<ClassMember[] | null>(null);
  const [name, setName] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  const [busy, setBusy] = React.useState(false);
  const [importText, setImportText] = React.useState("");
  const [importPreview, setImportPreview] = React.useState<string[] | null>(null);
  const docxInputRef = React.useRef<HTMLInputElement>(null);
  const [generateCount, setGenerateCount] = React.useState("20");

  const load = React.useCallback(async () => {
    setError(null);
    try {
      const list = await classesApi.list();
      const row = list.find((c) => c.id === classId);
      if (!row) {
        setError("Класс не найден");
        return;
      }
      setMeta({
        id: row.id,
        name: row.name,
        created_at: row.created_at,
        updated_at: row.updated_at,
      });
      setName(row.name);
      setMembers(await classesApi.listMembers(classId));
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Не удалось загрузить класс."
      );
    }
  }, [classId]);

  React.useEffect(() => {
    void load();
  }, [load]);

  const saveName = async () => {
    const trimmed = name.trim();
    if (!trimmed || !meta) return;
    setBusy(true);
    setError(null);
    try {
      await classesApi.update(classId, trimmed);
      await load();
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Не удалось сохранить название."
      );
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async () => {
    if (!window.confirm("Удалить класс и весь состав?")) return;
    setBusy(true);
    try {
      await classesApi.delete(classId);
      router.push("/classes");
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Не удалось удалить класс."
      );
      setBusy(false);
    }
  };

  const handleGenerate = async () => {
    const count = Number.parseInt(generateCount, 10);
    if (!Number.isFinite(count) || count < 1 || count > 60) {
      setError("Укажите число от 1 до 60");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      setMembers(await classesApi.generateNames(classId, count));
      setImportPreview(null);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Не удалось сгенерировать имена."
      );
    } finally {
      setBusy(false);
    }
  };

  const handleImportPreview = async () => {
    setBusy(true);
    setError(null);
    try {
      const res = await classesApi.importMembers(classId, importText, false);
      setImportPreview(res.names);
    } catch (err) {
      setImportPreview(null);
      setError(
        err instanceof ApiError ? err.message : "Не удалось разобрать список."
      );
    } finally {
      setBusy(false);
    }
  };

  const handleDocxImport = async (apply: boolean) => {
    const file = docxInputRef.current?.files?.[0];
    if (!file) {
      setError("Выберите файл .docx");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const res = await classesApi.importMembersDocx(classId, file, apply);
      if (apply) {
        setMembers(res.members ?? []);
        setImportPreview(null);
        if (docxInputRef.current) docxInputRef.current.value = "";
      } else {
        setImportPreview(res.names);
      }
    } catch (err) {
      setImportPreview(null);
      setError(
        err instanceof ApiError ? err.message : "Не удалось прочитать DOCX."
      );
    } finally {
      setBusy(false);
    }
  };

  const handleImportApply = async () => {
    setBusy(true);
    setError(null);
    try {
      const res = await classesApi.importMembers(classId, importText, true);
      setMembers(res.members ?? []);
      setImportPreview(null);
      setImportText("");
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Не удалось добавить учеников."
      );
    } finally {
      setBusy(false);
    }
  };

  const removeMember = async (memberId: number) => {
    if (!members) return;
    const next = members.filter((m) => m.id !== memberId);
    setBusy(true);
    setError(null);
    try {
      setMembers(
        await classesApi.replaceMembers(
          classId,
          next.map((m) => ({ display_name: m.display_name }))
        )
      );
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Не удалось обновить состав."
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <AppShellHeader
        title={meta?.name ?? "Класс"}
        subtitle="Состав для раздачи вариантов"
      >
        <Link href="/classes">
          <Button variant="ghost" size="sm" className="gap-2">
            <ProductIcon name="arrow-left" size="sm" />
            К списку
          </Button>
        </Link>
        <LogoutButton />
      </AppShellHeader>

      {error ? (
        <p className="mb-4 text-sm text-destructive" role="alert">
          {error}
        </p>
      ) : null}

      <div className="space-y-8">
        <section className="rounded-lg border border-border bg-card p-6 shadow-sm">
          <h2 className="text-lg font-semibold">Название класса</h2>
          <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-end">
            <Input
              value={name}
              onChange={(e) => setName(e.target.value)}
              maxLength={120}
              className="sm:max-w-xs"
            />
            <Button onClick={() => void saveName()} disabled={busy}>
              Сохранить
            </Button>
            <Button
              variant="outline"
              onClick={() => void handleDelete()}
              disabled={busy}
              className="text-destructive hover:text-destructive"
            >
              Удалить класс
            </Button>
          </div>
        </section>

        <section className="rounded-lg border border-amber-200/80 bg-amber-50/80 p-4 text-sm text-amber-950 dark:border-amber-900/50 dark:bg-amber-950/30 dark:text-amber-100">
          Рекомендуем псевдонимы вместо реальных ФИО. Так проще соблюдать
          требования к персональным данным.
        </section>

        <section className="rounded-lg border border-border bg-card p-6 shadow-sm">
          <h2 className="text-lg font-semibold">Сгенерировать псевдонимы</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Добавятся к текущему составу (не заменят его).
          </p>
          <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-end">
            <div>
              <label className="text-sm font-medium" htmlFor="gen-count">
                Сколько
              </label>
              <Input
                id="gen-count"
                type="number"
                min={1}
                max={60}
                className="mt-1.5 w-28"
                value={generateCount}
                onChange={(e) => setGenerateCount(e.target.value)}
              />
            </div>
            <Button onClick={() => void handleGenerate()} disabled={busy}>
              Сгенерировать
            </Button>
          </div>
        </section>

        <section className="rounded-lg border border-border bg-card p-6 shadow-sm">
          <h2 className="text-lg font-semibold">Вставить список</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            По одному имени на строку или через запятую.
          </p>
          <Textarea
            className="mt-4 min-h-[120px]"
            placeholder={"Ученик 1\nУченик 2\n…"}
            value={importText}
            onChange={(e) => setImportText(e.target.value)}
          />
          <div className="mt-3 flex flex-wrap gap-2">
            <Button
              variant="outline"
              onClick={() => void handleImportPreview()}
              disabled={busy || !importText.trim()}
            >
              Предпросмотр
            </Button>
            <Button
              onClick={() => void handleImportApply()}
              disabled={busy || !importText.trim()}
            >
              Добавить в класс
            </Button>
          </div>
          {importPreview ? (
            <p className="mt-3 text-sm text-muted-foreground">
              Будет добавлено: {importPreview.length} —{" "}
              {importPreview.slice(0, 5).join(", ")}
              {importPreview.length > 5 ? "…" : ""}
            </p>
          ) : null}
        </section>

        <section className="rounded-lg border border-border bg-card p-6 shadow-sm">
          <h2 className="text-lg font-semibold">Импорт из Word</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Файл .docx: по одному имени в абзаце (как в списке класса).
          </p>
          <input
            ref={docxInputRef}
            type="file"
            accept=".docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            className="mt-4 block w-full text-sm text-muted-foreground file:mr-3 file:rounded-md file:border-0 file:bg-muted file:px-3 file:py-2 file:text-sm file:font-medium file:text-foreground"
          />
          <div className="mt-3 flex flex-wrap gap-2">
            <Button
              variant="outline"
              disabled={busy}
              onClick={() => void handleDocxImport(false)}
            >
              Предпросмотр
            </Button>
            <Button disabled={busy} onClick={() => void handleDocxImport(true)}>
              Добавить из DOCX
            </Button>
          </div>
        </section>

        <section>
          <h2 className="mb-3 text-lg font-semibold">
            Состав{" "}
            {members ? (
              <span className="text-base font-normal text-muted-foreground">
                ({members.length})
              </span>
            ) : null}
          </h2>
          {members === null ? (
            <p className="text-sm text-muted-foreground">Загрузка…</p>
          ) : members.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              Состав пуст. Сгенерируйте псевдонимы или вставьте список.
            </p>
          ) : (
            <ul className="divide-y divide-border rounded-lg border border-border bg-card">
              {members.map((m) => (
                <li
                  key={m.id}
                  className="flex items-center justify-between gap-4 px-4 py-3"
                >
                  <span className="text-foreground">{m.display_name}</span>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="text-muted-foreground"
                    disabled={busy}
                    onClick={() => void removeMember(m.id)}
                  >
                    Удалить
                  </Button>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </>
  );
}
