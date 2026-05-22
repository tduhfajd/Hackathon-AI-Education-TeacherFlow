"use client";

import type { ComponentProps } from "react";

import { ProductIcon } from "@/components/icons/product-icon";
import {
  PIPELINE_STEPS,
  PIPELINE_STEP_LABELS,
  type PipelineStepId,
} from "@/lib/pipeline-steps";
import { cn } from "@/lib/utils";

type Props = {
  currentStepKey: string | null;
  currentStep: string | null;
  completedStepKeys: string[];
  /** Shown under the rail (e.g. repair / save). */
  detail?: string | null;
};

const STEP_ICONS: Record<PipelineStepId, ComponentProps<typeof ProductIcon>["name"]> = {
  analyze: "file-text",
  generate: "sparkles",
  variants_draft: "layout-grid",
  judge: "shield-check",
  profile_check: "scale",
};

function stepState(
  id: PipelineStepId,
  currentStepKey: string | null,
  completedStepKeys: string[]
): "done" | "active" | "pending" {
  if (completedStepKeys.includes(id)) return "done";
  if (currentStepKey === id) return "active";
  return "pending";
}

export function GenerationProgressRail({
  currentStepKey,
  currentStep,
  completedStepKeys,
  detail,
}: Props) {
  return (
    <div
      className="space-y-3 rounded-md border bg-muted/20 px-4 py-3"
      role="status"
      aria-live="polite"
      aria-busy={currentStepKey !== null && currentStepKey !== "save"}
    >
      <ol className="grid gap-2 sm:grid-cols-2 lg:grid-cols-5">
        {PIPELINE_STEPS.map((id) => {
          const state = stepState(id, currentStepKey, completedStepKeys);
          return (
            <li
              key={id}
              className={cn(
                "flex items-center gap-2 rounded-md px-2 py-1.5 text-xs transition-colors",
                state === "active" && "bg-background shadow-sm ring-1 ring-border",
                state === "done" && "text-muted-foreground",
                state === "pending" && "text-muted-foreground/60"
              )}
            >
              {state === "done" ? (
                <ProductIcon
                  name="circle-check"
                  size="xs"
                  className="shrink-0 text-emerald-600"
                />
              ) : state === "active" ? (
                <ProductIcon
                  name={STEP_ICONS[id]}
                  size="xs"
                  className="shrink-0 animate-pulse text-primary"
                />
              ) : (
                <span
                  aria-hidden
                  className="inline-block h-3.5 w-3.5 shrink-0 rounded-full border border-border bg-background"
                />
              )}
              <span className="font-medium">
                {PIPELINE_STEP_LABELS[id]}
              </span>
            </li>
          );
        })}
      </ol>
      {(currentStep || detail) && (
        <div className="flex items-center gap-2 text-sm">
          <ProductIcon
            name="loader"
            size="sm"
            className="shrink-0 animate-spin text-primary"
          />
          <span className="font-medium">{detail ?? currentStep}</span>
        </div>
      )}
    </div>
  );
}
