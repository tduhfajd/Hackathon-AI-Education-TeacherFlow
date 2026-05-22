"use client";

import { Label } from "@/components/ui/label";
import { cn } from "@/lib/utils";

export type QualityMode = "fast" | "full";

const MODES: {
  id: QualityMode;
  title: string;
  description: string;
}[] = [
  {
    id: "fast",
    title: "Быстрый",
    description:
      "Черновик за ~30–60 с: генерация и детерминированные проверки без LLM-судей.",
  },
  {
    id: "full",
    title: "Полный",
    description:
      "Контрольная: структура, сложность и уникальность через судей (дольше, надёжнее).",
  },
];

interface Props {
  value: QualityMode;
  onChange: (mode: QualityMode) => void;
  disabled?: boolean;
}

export function QualityModePicker({ value, onChange, disabled }: Props) {
  return (
    <fieldset className="space-y-2" disabled={disabled}>
      <legend className="text-sm font-medium">Режим проверки</legend>
      <div className="grid gap-2 sm:grid-cols-2">
        {MODES.map((mode) => {
          const selected = value === mode.id;
          return (
            <label
              key={mode.id}
              className={cn(
                "flex cursor-pointer flex-col gap-1 rounded-lg border p-3 transition-colors",
                selected
                  ? "border-primary bg-primary/5 ring-1 ring-primary"
                  : "border-border hover:bg-muted/40",
                disabled && "cursor-not-allowed opacity-60"
              )}
            >
              <span className="flex items-center gap-2">
                <input
                  type="radio"
                  name="quality_mode"
                  value={mode.id}
                  checked={selected}
                  disabled={disabled}
                  onChange={() => onChange(mode.id)}
                  className="h-4 w-4"
                />
                <span className="text-sm font-medium">{mode.title}</span>
              </span>
              <span className="pl-6 text-xs text-muted-foreground">
                {mode.description}
              </span>
            </label>
          );
        })}
      </div>
      {value === "fast" ? (
        <p className="text-xs text-muted-foreground">
          Для контрольной работы или печати включите «Полный» — иначе нет
          полной проверки судьями.
        </p>
      ) : null}
    </fieldset>
  );
}
