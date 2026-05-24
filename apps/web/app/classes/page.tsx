"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { LogoutButton, useAuthGuard } from "@/components/auth/use-auth-guard";
import { AppPage, AppPageContainer } from "@/components/layout/app-page";
import {
  AppShellHeader,
  HelpNavLinkButton,
  NavLinkButton,
} from "@/components/layout/app-shell-header";
import { ProductIcon } from "@/components/icons/product-icon";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ApiError, classes as classesApi, type ClassSummary } from "@/lib/api-client";

export default function ClassesPage() {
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
          title="Классы"
          subtitle="Псевдонимы учеников для раздачи вариантов"
        >
          <HelpNavLinkButton />
          <NavLinkButton href="/dashboard" label="Рабочий стол" icon="clipboard-list" />
          <NavLinkButton href="/library" label="Библиотека" icon="library" />
          <LogoutButton />
        </AppShellHeader>

        <ClassesBody />
      </AppPageContainer>
    </AppPage>
  );
}

function ClassesBody() {
  const router = useRouter();
  const [items, setItems] = React.useState<ClassSummary[] | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [newName, setNewName] = React.useState("");
  const [creating, setCreating] = React.useState(false);

  const load = React.useCallback(async () => {
    setError(null);
    try {
      setItems(await classesApi.list());
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Не удалось загрузить классы."
      );
    }
  }, []);

  React.useEffect(() => {
    void load();
  }, [load]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    const name = newName.trim();
    if (!name) return;
    setCreating(true);
    setError(null);
    try {
      const created = await classesApi.create(name);
      setNewName("");
      router.push(`/classes/${created.id}`);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Не удалось создать класс."
      );
    } finally {
      setCreating(false);
    }
  };

  return (
    <div className="space-y-8">
      <section className="rounded-lg border border-border bg-card p-6 shadow-sm">
        <h2 className="text-lg font-semibold text-foreground">Новый класс</h2>
        <p className="mt-1 text-sm text-muted-foreground">
          Например, «5А» или «10Б — алгебра». Состав учеников добавляется на
          странице класса.
        </p>
        <form
          onSubmit={(e) => void handleCreate(e)}
          className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-end"
        >
          <div className="flex-1">
            <label className="text-sm font-medium text-foreground" htmlFor="class-name">
              Название
            </label>
            <Input
              id="class-name"
              className="mt-1.5"
              placeholder="5А"
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              maxLength={120}
            />
          </div>
          <Button type="submit" disabled={creating || !newName.trim()}>
            <ProductIcon name="plus" size="sm" />
            Создать
          </Button>
        </form>
      </section>

      {error ? (
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      ) : null}

      <section>
        <h2 className="mb-4 text-lg font-semibold text-foreground">Ваши классы</h2>
        {items === null ? (
          <p className="text-sm text-muted-foreground">Загрузка…</p>
        ) : items.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            Пока нет классов. Создайте первый — затем добавьте состав.
          </p>
        ) : (
          <ul className="divide-y divide-border rounded-lg border border-border bg-card">
            {items.map((item) => (
              <li key={item.id}>
                <Link
                  href={`/classes/${item.id}`}
                  className="flex items-center justify-between gap-4 px-4 py-4 transition-colors hover:bg-muted/50"
                >
                  <div>
                    <p className="font-medium text-foreground">{item.name}</p>
                    <p className="text-sm text-muted-foreground">
                      {item.member_count}{" "}
                      {item.member_count === 1
                        ? "ученик"
                        : item.member_count < 5
                          ? "ученика"
                          : "учеников"}
                    </p>
                  </div>
                  <ProductIcon name="users" size="sm" className="text-muted-foreground" />
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
