"use client";

import * as React from "react";

import {
  ApiError,
  generationJobs,
  variantSets,
  type CreateVariantSetRequest,
  type GenerationJob,
  type VariantSet,
} from "@/lib/api-client";

type FlowState =
  | { kind: "idle" }
  | { kind: "starting" }
  | {
      kind: "polling";
      variantSetId: number;
      jobId: number;
      job: GenerationJob | null;
    }
  | { kind: "ready"; variantSet: VariantSet }
  | { kind: "error"; message: string };

const POLL_INTERVAL_MS = 2000;
const TERMINAL_JOB_STATUSES = new Set(["ok", "failed"]);

export function useGenerationFlow() {
  const [state, setState] = React.useState<FlowState>({ kind: "idle" });

  const start = React.useCallback(async (body: CreateVariantSetRequest) => {
    setState({ kind: "starting" });
    try {
      const res = await variantSets.create(body);
      if (TERMINAL_JOB_STATUSES.has(res.status)) {
        // Idempotent replay of a finished set — skip polling, fetch directly.
        const vs = await variantSets.get(res.variant_set_id);
        setState({ kind: "ready", variantSet: vs });
        return;
      }
      setState({
        kind: "polling",
        variantSetId: res.variant_set_id,
        jobId: res.job_id,
        job: null,
      });
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.message
          : "Не удалось запустить генерацию.";
      setState({ kind: "error", message: msg });
    }
  }, []);

  React.useEffect(() => {
    if (state.kind !== "polling") return;
    const { jobId, variantSetId } = state;

    let cancelled = false;
    const tick = async () => {
      try {
        const job = await generationJobs.get(jobId);
        if (cancelled) return;

        if (job.status === "ok") {
          const vs = await variantSets.get(variantSetId);
          if (!cancelled) setState({ kind: "ready", variantSet: vs });
          return;
        }
        if (job.status === "failed") {
          const reason = job.error_detail || job.error_code || "unknown";
          setState({
            kind: "error",
            message: `Генерация не удалась: ${reason}`,
          });
          return;
        }
        // Still queued/running — keep the latest snapshot and continue.
        setState((prev) =>
          prev.kind === "polling" ? { ...prev, job } : prev
        );
      } catch (err) {
        if (cancelled) return;
        const msg =
          err instanceof ApiError
            ? err.message
            : "Не удалось получить статус генерации.";
        setState({ kind: "error", message: msg });
      }
    };

    // Kick off immediately so user sees status without 2s gap.
    void tick();
    const interval = setInterval(() => void tick(), POLL_INTERVAL_MS);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [state.kind === "polling" ? state.jobId : -1]);

  return { state, start };
}
