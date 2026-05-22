"use client";

import * as React from "react";

import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import type { NumberRangeKind, NumberRangeParams } from "@/lib/api-client";

interface Props {
  value: NumberRangeParams | null;
  onChange: (next: NumberRangeParams | null) => void;
  disabled?: boolean;
}

export function NumberRangePicker({ value, onChange, disabled }: Props) {
  const enabled = value !== null;
  const kind = value?.kind ?? "int";

  const setEnabled = (on: boolean) => {
    if (!on) {
      onChange(null);
      return;
    }
    onChange({ kind: "int" });
  };

  return (
    <div className="space-y-2 rounded-lg border border-border bg-card px-3 py-2.5">
      <label className="flex cursor-pointer items-start gap-2.5">
        <input
          type="checkbox"
          className="mt-0.5 size-4 shrink-0 accent-primary"
          checked={enabled}
          disabled={disabled}
          onChange={(e) => setEnabled(e.target.checked)}
        />
        <span className="space-y-0.5">
          <span className="block text-sm font-medium text-foreground">
            Ограничить диапазон чисел
          </span>
          <span className="block text-[11px] leading-snug text-muted-foreground">
            Для математики: min/max и тип (целые, десятичные, дроби)
          </span>
        </span>
      </label>
      {enabled ? (
        <div className="grid gap-3 sm:grid-cols-3">
          <div className="space-y-1">
            <Label htmlFor="nr_kind" className="text-xs">
              Тип
            </Label>
            <Select
              id="nr_kind"
              value={kind}
              disabled={disabled}
              onChange={(e) =>
                onChange({
                  ...value,
                  kind: e.target.value as NumberRangeKind,
                })
              }
            >
              <option value="int">Целые</option>
              <option value="decimal">Десятичные</option>
              <option value="fraction">Дроби</option>
            </Select>
          </div>
          <div className="space-y-1">
            <Label htmlFor="nr_min" className="text-xs">
              Мин.
            </Label>
            <input
              id="nr_min"
              type="number"
              disabled={disabled}
              className="flex h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
              value={value?.min ?? ""}
              onChange={(e) => {
                const raw = e.target.value;
                onChange({
                  kind,
                  max: value?.max,
                  min: raw === "" ? undefined : Number(raw),
                });
              }}
            />
          </div>
          <div className="space-y-1">
            <Label htmlFor="nr_max" className="text-xs">
              Макс.
            </Label>
            <input
              id="nr_max"
              type="number"
              disabled={disabled}
              className="flex h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
              value={value?.max ?? ""}
              onChange={(e) => {
                const raw = e.target.value;
                onChange({
                  kind,
                  min: value?.min,
                  max: raw === "" ? undefined : Number(raw),
                });
              }}
            />
          </div>
        </div>
      ) : null}
    </div>
  );
}
