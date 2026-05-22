"use client";

import * as React from "react";

import type { VariationType } from "@/lib/api-client";
import {
  VARIATION_PRESETS,
  presetMatchesSelection,
} from "@/lib/variation-presets";
import { cn } from "@/lib/utils";

interface Props {
  value: VariationType[];
  onChange: (next: VariationType[]) => void;
  disabled?: boolean;
}

export function VariationPresets({ value, onChange, disabled }: Props) {
  return (
    <div className="flex flex-wrap gap-2" role="group" aria-label="Пресеты вариации">
      {VARIATION_PRESETS.map((preset) => {
        const active = presetMatchesSelection(preset, value);
        return (
          <button
            key={preset.id}
            type="button"
            disabled={disabled}
            title={preset.hint}
            aria-pressed={active}
            onClick={() => onChange([...preset.types])}
            className={cn(
              "rounded-full border px-3 py-1 text-xs font-medium transition-colors",
              active
                ? "border-primary bg-primary/10 text-foreground"
                : "border-border bg-muted/30 text-muted-foreground hover:bg-muted/60 hover:text-foreground",
              disabled && "cursor-not-allowed opacity-60",
            )}
          >
            {preset.label}
          </button>
        );
      })}
    </div>
  );
}
