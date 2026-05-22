"use client";

import * as React from "react";

import { Label } from "@/components/ui/label";

interface Props {
  value: string[];
  onChange: (next: string[]) => void;
  referenceText: string;
  disabled?: boolean;
}

export function LockedFragmentsInput({
  value,
  onChange,
  referenceText,
  disabled,
}: Props) {
  const [draft, setDraft] = React.useState(value.join("\n"));

  React.useEffect(() => {
    setDraft(value.join("\n"));
  }, [value]);

  const commit = (text: string) => {
    const lines = text
      .split("\n")
      .map((l) => l.trim())
      .filter(Boolean);
    const unique = [...new Set(lines)].slice(0, 20);
    onChange(unique);
  };

  const addSelection = () => {
    const sel = window.getSelection()?.toString().trim();
    if (!sel || sel.length < 2) return;
    if (!referenceText.includes(sel)) return;
    const next = [...value, sel].filter((v, i, a) => a.indexOf(v) === i).slice(0, 20);
    onChange(next);
    setDraft(next.join("\n"));
  };

  return (
    <div className="space-y-2 rounded-lg border border-border bg-card px-3 py-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="text-sm font-medium text-foreground">
            Не менять фрагменты условия
          </p>
          <p className="text-[11px] text-muted-foreground">
            По одному фрагменту на строку или выделите текст в эталоне
          </p>
        </div>
        <button
          type="button"
          disabled={disabled}
          className="text-xs font-medium text-primary hover:underline disabled:opacity-50"
          onClick={addSelection}
        >
          + из выделения
        </button>
      </div>
      <div className="space-y-1">
        <Label htmlFor="locked_fragments" className="text-xs sr-only">
          Фрагменты
        </Label>
        <textarea
          id="locked_fragments"
          rows={3}
          disabled={disabled}
          className="w-full resize-y rounded-md border border-input bg-background px-3 py-2 text-sm"
          placeholder="Например: «Найдите площадь треугольника»"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onBlur={() => commit(draft)}
        />
      </div>
    </div>
  );
}
