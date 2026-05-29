"use client";

import type { MethodicalAdvice } from "@/lib/api-client";
import { OVERALL_LABELS } from "@/lib/methodical-labels";

/** Compact aligned / minor-issues / unavailable pill. Shared by both checks. */
export function OverallBadge({ advice }: { advice: MethodicalAdvice }) {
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

/** Full advice render (badge + per-axis notes). Reused by the reference and
 *  variant-set check panels. ``subjectNoun`` tunes the empty-state copy. */
export function MethodicalAdviceView({
  advice,
  subjectNoun = "варианты",
}: {
  advice: MethodicalAdvice;
  subjectNoun?: "варианты" | "эталон";
}) {
  if (advice.status === "error") {
    return (
      <div className="rounded-md border border-dashed bg-muted/20 px-3 py-3 text-sm text-muted-foreground">
        Сервис проверки временно недоступен. Это совещательная проверка —
        её можно повторить позже.
      </div>
    );
  }

  const emptyMessage =
    subjectNoun === "эталон"
      ? "Замечаний нет — эталон соответствует выбранным материалам."
      : "Замечаний нет — варианты соответствуют выбранным материалам.";

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2">
        <OverallBadge advice={advice} />
        <span className="text-xs text-muted-foreground">
          Материалов учтено: {advice.material_ids.length}
        </span>
      </div>

      {advice.notes.length === 0 ? (
        <p className="text-sm text-muted-foreground">{emptyMessage}</p>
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
