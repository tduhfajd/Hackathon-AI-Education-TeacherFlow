"use client";

import * as React from "react";

import { Button } from "@/components/ui/button";
import { variantSets } from "@/lib/api-client";

interface Props {
  variantSetId: number;
  variantIdx: number;
  onRefined: () => void;
  onClose: () => void;
}

const EXAMPLES = [
  "замени числа на двузначные",
  "используй дроби вместо целых чисел",
  "замени имена на английские",
  "переформулируй условие, сохранив смысл",
];

export function RefineModal({
  variantSetId,
  variantIdx,
  onRefined,
  onClose,
}: Props) {
  const [instruction, setInstruction] = React.useState("");
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await variantSets.refine(variantSetId, variantIdx, instruction.trim());
      onRefined();
      onClose();
    } catch {
      setError("Не удалось уточнить вариант. Попробуйте ещё раз.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
      role="dialog"
      aria-modal="true"
    >
      <div className="w-full max-w-md rounded-xl border bg-card p-6 shadow-xl">
        <h2 className="text-base font-semibold">
          Уточнить вариант #{variantIdx + 1}
        </h2>
        <p className="mt-1 text-sm text-muted-foreground">
          Опишите, что изменить. AI переформулирует вариант по вашей инструкции.
        </p>

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <textarea
            autoFocus
            className="w-full rounded-md border bg-background px-3 py-2 text-sm"
            rows={3}
            placeholder="Например: замени числа на двузначные"
            value={instruction}
            onChange={(e) => setInstruction(e.target.value)}
            disabled={loading}
          />

          <div className="flex flex-wrap gap-1.5">
            {EXAMPLES.map((ex) => (
              <button
                key={ex}
                type="button"
                className="rounded-full border px-2.5 py-1 text-xs text-muted-foreground hover:bg-muted hover:text-foreground"
                onClick={() => setInstruction(ex)}
              >
                {ex}
              </button>
            ))}
          </div>

          {error && (
            <p role="alert" className="text-xs text-destructive">
              {error}
            </p>
          )}

          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" size="sm" onClick={onClose}>
              Отмена
            </Button>
            <Button
              type="submit"
              size="sm"
              disabled={loading || !instruction.trim()}
            >
              {loading ? "Уточняю…" : "Уточнить"}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
