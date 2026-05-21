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
const READY_SET_STATUSES = new Set(["ok", "partial"]);

export function useGenerationFlow() {
  const [state, setState] = React.useState<FlowState>({ kind: "idle" });
  const [regeneratingIdx, setRegeneratingIdx] = React.useState<number | null>(
    null
  );
  const [regenJobId, setRegenJobId] = React.useState<number | null>(null);
  const [regenError, setRegenError] = React.useState<string | null>(null);

  const start = React.useCallback(async (body: CreateVariantSetRequest) => {
    setState({ kind: "starting" });
    try {
      const res = await variantSets.create(body);
      if (READY_SET_STATUSES.has(res.status)) {
        // Idempotent replay of a finished set — skip polling, fetch directly.
        const vs = await variantSets.get(res.variant_set_id);
        setState({ kind: "ready", variantSet: vs });
        return;
      }
      if (res.status === "failed") {
        const vs = await variantSets.get(res.variant_set_id);
        const job = vs.latest_job;
        const reason = job?.error_detail || job?.error_code || "unknown";
        setState({
          kind: "error",
          message: `Генерация не удалась: ${reason}`,
        });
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

  // Poll for full generation.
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

    void tick();
    const interval = setInterval(() => void tick(), POLL_INTERVAL_MS);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [state.kind === "polling" ? state.jobId : -1]);

  // Regenerate a single variant.
  const regenerate = React.useCallback(
    async (variantSetId: number, variantIdx: number) => {
      setRegeneratingIdx(variantIdx);
      setRegenError(null);
      try {
        const res = await variantSets.regenerate(variantSetId, variantIdx);
        setRegenJobId(res.job_id);
      } catch (err) {
        const msg =
          err instanceof ApiError
            ? err.message
            : "Не удалось запустить перегенерацию.";
        setRegenError(msg);
        setRegeneratingIdx(null);
      }
    },
    []
  );

  // Poll for regenerate-single job.
  React.useEffect(() => {
    if (regenJobId === null) return;
    if (state.kind !== "ready") return;
    const { variantSet } = state;

    let cancelled = false;
    const tick = async () => {
      try {
        const job = await generationJobs.get(regenJobId);
        if (cancelled) return;

        if (job.status === "ok") {
          const vs = await variantSets.get(variantSet.id);
          if (!cancelled) {
            setState({ kind: "ready", variantSet: vs });
            setRegeneratingIdx(null);
            setRegenJobId(null);
          }
          return;
        }
        if (job.status === "failed") {
          const reason = job.error_detail || job.error_code || "unknown";
          setRegenError(`Перегенерация не удалась: ${reason}`);
          setRegeneratingIdx(null);
          setRegenJobId(null);
          return;
        }
      } catch (err) {
        if (cancelled) return;
        const msg =
          err instanceof ApiError
            ? err.message
            : "Не удалось получить статус перегенерации.";
        setRegenError(msg);
        setRegeneratingIdx(null);
        setRegenJobId(null);
      }
    };

    void tick();
    const interval = setInterval(() => void tick(), POLL_INTERVAL_MS);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [regenJobId]);

  return { state, start, regenerate, regeneratingIdx, regenError };
}
