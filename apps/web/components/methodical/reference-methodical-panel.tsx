"use client";

import * as React from "react";
import Link from "next/link";

import { Button } from "@/components/ui/button";
import {
  MethodicalAdviceView,
  OverallBadge,
} from "@/components/methodical/methodical-advice-view";
import {
  ApiError,
  methodical as methodicalApi,
  tasks as tasksApi,
  type MethodicalAdvice,
  type MethodicalMaterial,
} from "@/lib/api-client";
import { materialTypeLabel } from "@/lib/methodical-labels";

const MAX_SELECT = 5;

type Props = {
  taskId: number;
  /** Stored advice from a prior reference check (tasks.methodical_advice). */
  initialAdvice?: MethodicalAdvice | null;
  /** Cassette key for recorded/gigachat backends. */
  fixtureId?: string;
};

/** Reference-first methodical check: validate the эталон against the teacher's
 *  materials *before* generation. Independent of the variant-set check. */
export function ReferenceMethodicalPanel({
  taskId,
  initialAdvice,
  fixtureId,
}: Props) {
  const [open, setOpen] = React.useState(false);
  const [materials, setMaterials] = React.useState<MethodicalMaterial[] | null>(
    null
  );
  const [selected, setSelected] = React.useState<Set<number>>(new Set());
  const [auto, setAuto] = React.useState(true);
  const [advice, setAdvice] = React.useState<MethodicalAdvice | null>(
    initialAdvice ?? null
  );
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const loadMaterials = React.useCallback(async () => {
    if (materials !== null) return;
    try {
      setMaterials(await methodicalApi.list());
    } catch {
      setMaterials([]);
    }
  }, [materials]);

  const onToggleOpen = () => {
    const next = !open;
    setOpen(next);
    if (next) void loadMaterials();
  };

  const toggleSelect = (id: number) => {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else if (next.size < MAX_SELECT) {
        next.add(id);
      }
      return next;
    });
  };

  const runCheck = async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await tasksApi.methodicalCheck(taskId, {
        auto,
        material_ids: auto ? undefined : Array.from(selected),
        fixture_id: fixtureId,
      });
      setAdvice(result);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Не удалось выполнить проверку."
      );
    } finally {
      setLoading(false);
    }
  };

  const canRun = auto || selected.size > 0;
  const hasMaterials = materials === null || materials.length > 0;

  return (
    <section className="rounded-lg border bg-card p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold">
            Проверить эталон по методическим материалам
          </h3>
          <p className="text-xs text-muted-foreground">
            Совещательная проверка эталона до генерации — поможет привести
            задание в соответствие материалам.
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={onToggleOpen}>
          {open ? "Свернуть" : "Проверить"}
        </Button>
      </div>

      {open ? (
        <div className="mt-4 space-y-4">
          {materials !== null && materials.length === 0 ? (
            <p className="rounded-md border border-dashed bg-muted/20 px-3 py-3 text-sm text-muted-foreground">
              У вас пока нет методических материалов.{" "}
              <Link
                href="/methodical"
                className="font-medium text-foreground underline"
              >
                Загрузите первый
              </Link>
              , чтобы проверить эталон.
            </p>
          ) : (
            <>
              <label className="flex cursor-pointer items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  className="size-4 accent-primary"
                  checked={auto}
                  onChange={(e) => setAuto(e.target.checked)}
                />
                Подобрать материалы автоматически (по предмету и классу + общие)
              </label>

              {!auto && materials !== null ? (
                <ul className="max-h-48 space-y-1 overflow-y-auto rounded-md border p-2">
                  {materials.map((m) => {
                    const checked = selected.has(m.id);
                    const disabled = !checked && selected.size >= MAX_SELECT;
                    return (
                      <li key={m.id}>
                        <label
                          className={`flex cursor-pointer items-center gap-2 rounded px-2 py-1 text-sm hover:bg-muted ${
                            disabled ? "opacity-50" : ""
                          }`}
                        >
                          <input
                            type="checkbox"
                            className="size-4 accent-primary"
                            checked={checked}
                            disabled={disabled}
                            onChange={() => toggleSelect(m.id)}
                          />
                          <span className="truncate">{m.title}</span>
                          <span className="ml-auto shrink-0 text-xs text-muted-foreground">
                            {materialTypeLabel(m.material_type)}
                          </span>
                        </label>
                      </li>
                    );
                  })}
                </ul>
              ) : null}

              {!auto ? (
                <p className="text-xs text-muted-foreground">
                  Выбрано {selected.size} из {MAX_SELECT}.
                </p>
              ) : null}

              <Button
                size="sm"
                onClick={() => void runCheck()}
                disabled={loading || !canRun || !hasMaterials}
              >
                {loading ? "Проверяю…" : "Проверить эталон"}
              </Button>
            </>
          )}

          {error ? (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          ) : null}

          {advice ? (
            <MethodicalAdviceView advice={advice} subjectNoun="эталон" />
          ) : null}
        </div>
      ) : advice ? (
        <div className="mt-3">
          <OverallBadge advice={advice} />
        </div>
      ) : null}
    </section>
  );
}
