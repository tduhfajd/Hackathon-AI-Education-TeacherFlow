"use client";

import * as React from "react";

import {
  ApiError,
  generationJobs,
  subscribeJobStream,
  variantSets,
  type CreateVariantSetRequest,
  type GenerationJob,
  type VariantSet,
} from "@/lib/api-client";
import { applyJobStep } from "@/lib/pipeline-steps";

type FlowState =
  | { kind: "idle" }
  | { kind: "starting" }
  | {
      kind: "polling";
      variantSetId: number;
      jobId: number;
      job: GenerationJob | null;
      draftVariantSet: VariantSet | null;
      completedStepKeys: string[];
      currentStepKey: string | null;
      currentStep: string | null;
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
  const [deletingIdx, setDeletingIdx] = React.useState<number | null>(null);
  const [regenJobId, setRegenJobId] = React.useState<number | null>(null);
  const [regenError, setRegenError] = React.useState<string | null>(null);
  const [deleteError, setDeleteError] = React.useState<string | null>(null);

  const reloadVariantSet = React.useCallback(async (variantSetId: number) => {
    const vs = await variantSets.get(variantSetId);
    setState({ kind: "ready", variantSet: vs });
  }, []);

  const loadLatestForTask = React.useCallback(async (taskId: number) => {
    try {
      const vs = await variantSets.latestForTask(taskId);
      if (vs === null) return;
      setState((prev) =>
        prev.kind === "idle" ? { kind: "ready", variantSet: vs } : prev
      );
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.message
          : "Не удалось загрузить готовые варианты.";
      setState((prev) =>
        prev.kind === "idle" ? { kind: "error", message: msg } : prev
      );
    }
  }, []);

  const start = React.useCallback(async (body: CreateVariantSetRequest) => {
    setState({ kind: "starting" });
    try {
      const res = await variantSets.create(body);
      if (READY_SET_STATUSES.has(res.status)) {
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
        draftVariantSet: null,
        completedStepKeys: [],
        currentStepKey: "analyze",
        currentStep: "Анализирую задание…",
      });
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.message
          : "Не удалось запустить генерацию.";
      setState({ kind: "error", message: msg });
    }
  }, []);

  // SSE progress with polling fallback.
  React.useEffect(() => {
    if (state.kind !== "polling") return;
    const { jobId, variantSetId } = state;

    let cancelled = false;
    let pollInterval: ReturnType<typeof setInterval> | null = null;

    const loadDraft = async () => {
      const vs = await variantSets.get(variantSetId);
      if (cancelled || vs.variants.length === 0) return;
      setState((prev) =>
        prev.kind === "polling" ? { ...prev, draftVariantSet: vs } : prev
      );
    };

    const finishOk = async () => {
      const vs = await variantSets.get(variantSetId);
      if (!cancelled) setState({ kind: "ready", variantSet: vs });
    };

    const finishFailed = (reason: string) => {
      if (!cancelled) {
        setState({ kind: "error", message: `Генерация не удалась: ${reason}` });
      }
    };

    const startPolling = () => {
      if (pollInterval) return;
      const tick = async () => {
        try {
          const job = await generationJobs.get(jobId);
          if (cancelled) return;
          if (job.status === "ok") {
            await finishOk();
            return;
          }
          if (job.status === "failed") {
            finishFailed(job.error_detail || job.error_code || "unknown");
            return;
          }
          const applied = applyJobStep(job.step);
          setState((prev) =>
            prev.kind === "polling"
              ? { ...prev, job, ...applied }
              : prev
          );
          if (job.step === "variants_draft") {
            await loadDraft();
          }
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
      pollInterval = setInterval(() => void tick(), POLL_INTERVAL_MS);
    };

    const unsubscribe = subscribeJobStream(jobId, {
      onStep: (stepKey) => {
        if (cancelled) return;
        const applied = applyJobStep(stepKey);
        setState((prev) => {
          if (prev.kind !== "polling") return prev;
          return {
            ...prev,
            ...applied,
          };
        });
        if (stepKey === "variants_draft") {
          void loadDraft();
        }
      },
      onVariantsDraft: () => {
        void loadDraft();
      },
      onDone: async (payload) => {
        if (cancelled) return;
        if (payload.status === "ok" || payload.status === "partial") {
          await finishOk();
        } else {
          finishFailed(payload.error_detail || payload.status);
        }
      },
      onError: () => {
        if (!cancelled) startPolling();
      },
    });

    return () => {
      cancelled = true;
      unsubscribe();
      if (pollInterval) clearInterval(pollInterval);
    };
  }, [state.kind === "polling" ? state.jobId : -1]);

  const deleteVariant = React.useCallback(
    async (variantSetId: number, variantIdx: number) => {
      if (state.kind !== "ready") return;
      setDeletingIdx(variantIdx);
      setDeleteError(null);
      try {
        await variantSets.deleteVariant(variantSetId, variantIdx);
        const vs = await variantSets.get(variantSetId);
        setState({ kind: "ready", variantSet: vs });
      } catch (err) {
        const msg =
          err instanceof ApiError
            ? err.message
            : "Не удалось удалить вариант.";
        setDeleteError(msg);
      } finally {
        setDeletingIdx(null);
      }
    },
    [state],
  );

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
  }, [regenJobId, state.kind === "ready" ? state.variantSet.id : -1]);

  return {
    state,
    start,
    regenerate,
    deleteVariant,
    reloadVariantSet,
    loadLatestForTask,
    regeneratingIdx,
    deletingIdx,
    regenError,
    deleteError,
  };
}
