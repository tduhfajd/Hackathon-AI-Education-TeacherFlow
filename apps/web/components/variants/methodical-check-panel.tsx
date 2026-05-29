"use client";

import * as React from "react";
import Link from "next/link";

import { Button } from "@/components/ui/button";
import {
  ApiError,
  methodical as methodicalApi,
  variantSets as variantSetsApi,
  type MethodicalAdvice,
  type MethodicalMaterial,
} from "@/lib/api-client";
import { materialTypeLabel, OVERALL_LABELS } from "@/lib/methodical-labels";

const MAX_SELECT = 5;

type Props = {
  variantSetId: number;
  taskSubject: string;
  /** Stored advice from a prior check (variant_sets.methodical_advice). */
  initialAdvice?: MethodicalAdvice | null;
  /** Cassette key for recorded/gigachat backends (mirrors generation). */
  fixtureId?: string;
};

export function MethodicalCheckPanel({
  variantSetId,
  taskSubject,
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
      const list = await methodicalApi.list();
      setMaterials(list);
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
      const result = await variantSetsApi.methodicalCheck(variantSetId, {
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
            Соответствие методическим материалам
          </h3>
          <p className="text-xs text-muted-foreground">
            Рекомендательная проверка — не блокирует варианты.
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
              , чтобы запустить проверку.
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
                {loading ? "Проверяю…" : "Запустить проверку"}
              </Button>
            </>
          )}

          {error ? (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          ) : null}

          {advice ? (
            <MethodicalAdviceView advice={advice} taskSubject={taskSubject} />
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

function OverallBadge({ advice }: { advice: MethodicalAdvice }) {
  if (advice.status === "error") {
    return (
      <span className="inline-flex items-center rounded-full bg-muted px-2.5 py-1 text-xs text-muted-foreground">
        Проверка недоступна
      </span>
    );
  }
  const aligned = advice.overall === "aligned";
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-medium ${
        aligned
          ? "bg-emerald-100 text-emerald-800"
          : "bg-amber-100 text-amber-800"
      }`}
    >
      {OVERALL_LABELS[advice.overall]}
    </span>
  );
}

function MethodicalAdviceView({
  advice,
  taskSubject,
}: {
  advice: MethodicalAdvice;
  taskSubject: string;
}) {
  void taskSubject;
  if (advice.status === "error") {
    return (
      <div className="rounded-md border border-dashed bg-muted/20 px-3 py-3 text-sm text-muted-foreground">
        Сервис проверки временно недоступен. Варианты остаются готовыми к
        использованию — проверку можно повторить позже.
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2">
        <OverallBadge advice={advice} />
        <span className="text-xs text-muted-foreground">
          Материалов учтено: {advice.material_ids.length}
        </span>
      </div>

      {advice.notes.length === 0 ? (
        <p className="text-sm text-muted-foreground">
          Замечаний нет — варианты соответствуют выбранным материалам.
        </p>
      ) : (
        <ul className="space-y-2">
          {advice.notes.map((note, i) => (
            <li
              key={i}
              className="rounded-md border bg-background px-3 py-2 text-sm"
            >
              <div className="flex items-center gap-2">
                <span
                  className={`inline-flex size-2 shrink-0 rounded-full ${
                    note.severity === "warn" ? "bg-amber-500" : "bg-emerald-500"
                  }`}
                  aria-hidden
                />
                <span className="font-medium">{note.axis}</span>
                {note.variant_indexes.length > 0 ? (
                  <span className="text-xs text-muted-foreground">
                    варианты:{" "}
                    {note.variant_indexes.map((n) => `#${n + 1}`).join(", ")}
                  </span>
                ) : null}
              </div>
              <p className="mt-1 text-muted-foreground">{note.message}</p>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
