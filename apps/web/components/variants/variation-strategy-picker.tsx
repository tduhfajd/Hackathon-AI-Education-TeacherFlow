"use client";

import * as React from "react";

import { ProductIcon } from "@/components/icons/product-icon";
import {
  DEFAULT_VARIATION_TYPES,
  type VariationType,
} from "@/lib/api-client";
import { VARIATION_STRATEGIES } from "@/lib/variation-strategies";
import { cn } from "@/lib/utils";

interface Props {
  value: VariationType[];
  onChange: (next: VariationType[]) => void;
  disabled?: boolean;
}

export function VariationStrategyPicker({ value, onChange, disabled }: Props) {
  const toggle = (type: VariationType) => {
    if (disabled) return;
    if (value.includes(type)) {
      const next = value.filter((t) => t !== type);
      onChange(next.length > 0 ? next : value);
      return;
    }
    onChange([...value, type]);
  };

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs font-medium text-foreground">
          Стратегии вариации
        </p>
        <p className="text-[11px] text-muted-foreground">
          Минимум одна · влияет на промпт генератора
        </p>
      </div>
      <div
        className="flex flex-col gap-2 sm:flex-row sm:flex-wrap"
        role="group"
        aria-label="Стратегии вариации"
      >
        {DEFAULT_VARIATION_TYPES.map((type) => {
          const meta = VARIATION_STRATEGIES[type];
          const selected = value.includes(type);
          return (
            <button
              key={type}
              type="button"
              disabled={disabled}
              aria-pressed={selected}
              onClick={() => toggle(type)}
              className={cn(
                "flex min-w-0 flex-1 basis-full items-start gap-2.5 rounded-lg border px-3 py-2.5 text-left transition-colors sm:basis-[calc(33.333%-0.5rem)] sm:min-w-[10rem]",
                selected
                  ? "border-primary/40 bg-primary/5 ring-1 ring-primary/20"
                  : "border-border bg-card hover:bg-muted/50",
                disabled && "cursor-not-allowed opacity-60",
              )}
            >
              <span
                className={cn(
                  "mt-0.5 flex size-4 shrink-0 items-center justify-center rounded border",
                  selected
                    ? "border-primary bg-primary text-primary-foreground"
                    : "border-border bg-background",
                )}
                aria-hidden
              >
                {selected ? (
                  <span className="text-[10px] font-bold leading-none">✓</span>
                ) : null}
              </span>
              <span className="min-w-0 space-y-0.5">
                <span className="flex items-center gap-1.5 text-sm font-medium text-foreground">
                  <ProductIcon
                    name={meta.icon}
                    size="sm"
                    className="text-muted-foreground"
                  />
                  {meta.label}
                </span>
                <span className="block text-[11px] leading-snug text-muted-foreground">
                  {meta.hint}
                </span>
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
