"use client";

import * as React from "react";

import { Button } from "@/components/ui/button";
import {
  tasks as tasksApi,
  variantSets,
  type ModificationEvent,
} from "@/lib/api-client";

const EVENT_LABELS: Record<string, string> = {
  task_edited: "Редактирование эталона",
  variant_edited: "Редактирование",
  variant_regenerated: "Перегенерация",
  variant_deleted: "Удаление",
  generation_completed: "Генерация",
  export_pdf: "Экспорт PDF",
  export_docx: "Экспорт DOCX",
  export_zip: "Экспорт ZIP",
};

type ReferenceProps = {
  scope: "reference";
  taskId: number;
  onRolledBack?: () => void;
};

type VariantProps = {
  scope?: "variant";
  taskId: number;
  variantSetId: number;
  variantIdx: number;
  variantId?: number;
  onRolledBack?: () => void;
};

type Props = ReferenceProps | VariantProps;

function isReferenceScope(props: Props): props is ReferenceProps {
  return props.scope === "reference";
}

export function ModificationHistory(props: Props) {
  const { taskId, onRolledBack } = props;
  const [events, setEvents] = React.useState<ModificationEvent[]>([]);
  const [open, setOpen] = React.useState(false);
  const [busyId, setBusyId] = React.useState<number | null>(null);
  const [error, setError] = React.useState<string | null>(null);

  const referenceMode = isReferenceScope(props);
  const variantSetId = referenceMode ? undefined : props.variantSetId;
  const variantIdx = referenceMode ? undefined : props.variantIdx;
  const variantId = referenceMode ? undefined : props.variantId;

  const load = React.useCallback(async () => {
    try {
      const all = await tasksApi.modificationEvents(taskId, 80);
      const filtered = referenceMode
        ? all.filter(
            (e) =>
              e.event_type === "task_edited" &&
              e.variant_id == null &&
              e.variant_set_id == null,
          )
        : all.filter((e) => {
            const idx = e.detail?.variant_idx;
            if (typeof idx === "number" && idx === variantIdx) return true;
            if (variantId != null && e.variant_id === variantId) return true;
            return false;
          });
      setEvents(filtered.slice(0, 8));
    } catch {
      setEvents([]);
    }
  }, [taskId, referenceMode, variantIdx, variantId]);

  React.useEffect(() => {
    if (open) void load();
  }, [open, load]);

  const editedType = referenceMode ? "task_edited" : "variant_edited";

  const rollback = async (eventId: number) => {
    setBusyId(eventId);
    setError(null);
    try {
      if (referenceMode) {
        await tasksApi.rollback(taskId, eventId);
      } else {
        await variantSets.rollback(variantSetId!, variantIdx!, eventId);
      }
      onRolledBack?.();
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Не удалось откатить");
    } finally {
      setBusyId(null);
    }
  };

  const restorable = events.filter(
    (e) =>
      e.event_type === editedType &&
      e.detail?.before &&
      !e.detail?.rollback_from_event_id,
  );

  if (restorable.length === 0 && !open) {
    return (
      <button
        type="button"
        className="text-xs text-muted-foreground hover:text-foreground"
        onClick={() => setOpen(true)}
      >
        История
      </button>
    );
  }

  return (
    <div className="space-y-1">
      <button
        type="button"
        className="text-xs text-muted-foreground hover:text-foreground"
        onClick={() => setOpen((v) => !v)}
      >
        {open ? "Скрыть историю" : `История (${restorable.length})`}
      </button>
      {open ? (
        <ul className="space-y-1 rounded-md border border-border bg-muted/20 px-2 py-1.5 text-xs">
          {events.length === 0 ? (
            <li className="text-muted-foreground">Событий пока нет</li>
          ) : (
            events.map((e) => (
              <li
                key={e.id}
                className="flex flex-wrap items-center justify-between gap-2"
              >
                <span>
                  {EVENT_LABELS[e.event_type] ?? e.event_type} ·{" "}
                  {new Date(e.created_at).toLocaleString("ru-RU")}
                </span>
                {e.event_type === editedType &&
                e.detail?.before &&
                !e.detail?.rollback_from_event_id ? (
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    className="h-6 px-2 text-xs"
                    disabled={busyId === e.id}
                    onClick={() => void rollback(e.id)}
                  >
                    {busyId === e.id ? "…" : "Откатить"}
                  </Button>
                ) : null}
              </li>
            ))
          )}
        </ul>
      ) : null}
      {error ? (
        <p className="text-xs text-destructive" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  );
}
