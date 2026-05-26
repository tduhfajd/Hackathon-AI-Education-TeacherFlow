"use client";

import * as React from "react";
import { useRouter } from "next/navigation";

import { ProductIcon } from "@/components/icons/product-icon";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ApiError, classes as classesApi } from "@/lib/api-client";

type Props = {
  onCreated?: (classId: number) => void;
  /** Help center: show live form, block create/navigation. */
  demo?: boolean;
};

export function ClassCreateForm({ onCreated, demo = false }: Props) {
  const router = useRouter();
  const [newName, setNewName] = React.useState(demo ? "7Б — алгебра" : "");
  const [creating, setCreating] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (demo) return;
    const name = newName.trim();
    if (!name) return;
    setCreating(true);
    setError(null);
    try {
      const created = await classesApi.create(name);
      setNewName("");
      if (onCreated) {
        onCreated(created.id);
      } else {
        router.push(`/classes/${created.id}`);
      }
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Не удалось создать класс."
      );
    } finally {
      setCreating(false);
    }
  };

  return (
    <section
      className={
        demo
          ? "space-y-4"
          : "rounded-lg border border-border bg-card p-6 shadow-sm"
      }
    >
      {!demo ? (
        <>
          <h2 className="text-lg font-semibold text-foreground">Новый класс</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Например, «5А» или «10Б — алгебра». Состав учеников добавляется на
            странице класса.
          </p>
        </>
      ) : null}
      <form
        onSubmit={(e) => void handleCreate(e)}
        className={demo ? "space-y-3" : "mt-4 flex flex-col gap-3 sm:flex-row sm:items-end"}
      >
        <div className={demo ? "space-y-2" : "flex-1"}>
          <label
            className="text-sm font-medium text-foreground"
            htmlFor="class-name"
          >
            Название
          </label>
          <Input
            id="class-name"
            className={demo ? "" : "mt-1.5"}
            placeholder="5А"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            maxLength={120}
            readOnly={demo}
          />
        </div>
        <Button type="submit" disabled={demo || creating || !newName.trim()}>
          <ProductIcon name="plus" size="sm" />
          Создать
        </Button>
      </form>
      {error && !demo ? (
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      ) : null}
    </section>
  );
}
