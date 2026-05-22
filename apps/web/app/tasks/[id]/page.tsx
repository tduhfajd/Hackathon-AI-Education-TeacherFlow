"use client";

import * as React from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";

import { useAuthGuard } from "@/components/auth/use-auth-guard";
import { ProductIcon } from "@/components/icons/product-icon";
import { Button } from "@/components/ui/button";
import { VARIATION_ICONS } from "@/lib/icon-semantics";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { DeleteTaskButton } from "@/components/tasks/delete-task-button";
import { EditableReferenceBody } from "@/components/tasks/editable-reference-body";
import { EditableTaskTitle } from "@/components/tasks/editable-task-title";
import { ExportDownloadMenu } from "@/components/variants/export-download-menu";
import { VariantCard } from "@/components/variants/variant-card";
import { VariantDiffView } from "@/components/variants/variant-diff-view";
import { TrustStrip } from "@/components/variants/trust-strip";
import { VerdictHeader } from "@/components/variants/verdict-header";
import { useGenerationFlow } from "@/components/variants/use-generation-flow";
import {
  ApiError,
  tasks as tasksApi,
  share as shareApi,
  variantSets as variantSetsApi,
  DEFAULT_VARIATION_TYPES,
  type Task,
  type VariationType,
} from "@/lib/api-client";

// Day 5 (deprecated): fixture_id was hard-pinned per subject so the fake
// backend returned deterministic variants. As of P0-1 (2026-05-21) the
// frontend ALWAYS sends a deterministic per-task id (`user-${task.id}`).
// On LLM_BACKEND=gigachat this is just a cassette-key for logging.
// On LLM_BACKEND=fake|recorded a missing cassette now surfaces as a
// clear error instead of silently replaying m01/e01.

export default function TaskDetailPage() {
  const authState = useAuthGuard();
  const params = useParams<{ id: string }>();
  const taskId = Number(params.id);

  if (authState.kind === "loading") {
    return (
      <main className="flex min-h-screen items-center justify-center text-muted-foreground">
        Загрузка…
      </main>
    );
  }
  if (authState.kind === "unauthed") return null;

  if (!Number.isFinite(taskId)) {
    return (
      <main className="container mx-auto max-w-4xl px-6 py-10">
        <p className="text-sm text-destructive">Некорректный идентификатор.</p>
      </main>
    );
  }

  return (
    <main className="container mx-auto max-w-5xl px-6 py-10">
      <Link href="/dashboard">
        <Button variant="ghost" size="sm" className="-ml-3 gap-2">
          <ProductIcon name="arrow-left" size="sm" />
          Назад к списку
        </Button>
      </Link>
      <TaskDetailBody taskId={taskId} />
    </main>
  );
}

function TaskDetailBody({ taskId }: { taskId: number }) {
  const router = useRouter();
  const [task, setTask] = React.useState<Task | null>(null);
  const [loadError, setLoadError] = React.useState<string | null>(null);

  React.useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        const t = await tasksApi.get(taskId);
        if (!cancelled) setTask(t);
      } catch (err) {
        if (cancelled) return;
        const msg =
          err instanceof ApiError
            ? err.message
            : "Не удалось загрузить задание.";
        setLoadError(msg);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [taskId]);

  if (loadError) {
    return (
      <p className="mt-6 rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">
        {loadError}
      </p>
    );
  }
  if (task === null) {
    return (
      <p className="mt-6 text-sm text-muted-foreground">Загрузка задания…</p>
    );
  }

  return (
    <div className="mt-4 space-y-8">
      <ReferenceCard
        task={task}
        onTaskUpdated={setTask}
        onTaskDeleted={() => router.push("/library")}
      />
      <GenerationSection task={task} />
    </div>
  );
}

function ReferenceCard({
  task,
  onTaskUpdated,
  onTaskDeleted,
}: {
  task: Task;
  onTaskUpdated: (task: Task) => void;
  onTaskDeleted: () => void;
}) {
  return (
    <section className="rounded-lg border bg-card p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <EditableTaskTitle
          task={task}
          onUpdated={onTaskUpdated}
          as="h1"
          className="text-2xl font-semibold tracking-tight"
        />
        <DeleteTaskButton
          taskId={task.id}
          taskTitle={task.title}
          onDeleted={onTaskDeleted}
          variant="outline"
        />
      </div>
      <p className="mt-1 text-xs uppercase tracking-wide text-muted-foreground">
        Эталон
      </p>
      <EditableReferenceBody task={task} onUpdated={onTaskUpdated} />
    </section>
  );
}

const VARIATION_LABELS: Record<VariationType, string> = {
  numbers: "Числа",
  context: "Контекст",
  synonyms: "Синонимы",
};

function GenerationSection({ task }: { task: Task }) {
  const [nVariants, setNVariants] = React.useState(3);
  const [variationTypes, setVariationTypes] = React.useState<VariationType[]>(
    () => [...DEFAULT_VARIATION_TYPES]
  );
  const [viewMode, setViewMode] = React.useState<"cards" | "diff">("cards");
  const {
    state,
    start,
    regenerate,
    reloadVariantSet,
    loadLatestForTask,
    regeneratingIdx,
    regenError,
  } =
    useGenerationFlow();

  const fixture = `user-${task.id}`;

  React.useEffect(() => {
    void loadLatestForTask(task.id);
  }, [loadLatestForTask, task.id]);

  const toggleVariation = (type: VariationType) => {
    setVariationTypes((prev) => {
      if (prev.includes(type)) {
        const next = prev.filter((t) => t !== type);
        return next.length > 0 ? next : prev;
      }
      return [...prev, type];
    });
  };

  const onGenerate = () => {
    void start({
      task_id: task.id,
      n_variants: nVariants,
      fixture_id: fixture,
      variation_types: variationTypes,
    });
  };

  return (
    <section className="space-y-6">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold">Сгенерированные варианты</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Анализатор + 3 LLM-судьи проверят каждый вариант по сложности,
            структуре и уникальности.
          </p>
        </div>
        <div className="flex flex-col items-stretch gap-3 sm:items-end">
          <fieldset
            className="flex flex-wrap gap-4 rounded-md border border-border px-3 py-2"
            disabled={state.kind === "starting" || state.kind === "polling"}
          >
            <legend className="px-1 text-xs text-muted-foreground">
              Стратегии вариации
            </legend>
            {DEFAULT_VARIATION_TYPES.map((type) => (
              <label
                key={type}
                className="flex cursor-pointer items-center gap-2 text-sm"
              >
                <input
                  type="checkbox"
                  className="size-4 rounded border-border"
                  checked={variationTypes.includes(type)}
                  onChange={() => toggleVariation(type)}
                />
                <ProductIcon
                  name={VARIATION_ICONS[type]}
                  size="sm"
                  className="text-muted-foreground"
                />
                {VARIATION_LABELS[type]}
              </label>
            ))}
          </fieldset>
          <div className="flex items-end gap-3">
            <div className="space-y-1">
              <Label htmlFor="n_variants" className="text-xs">
                Количество
              </Label>
              <Select
                id="n_variants"
                value={String(nVariants)}
                onChange={(e) => setNVariants(Number(e.target.value))}
                disabled={state.kind === "starting" || state.kind === "polling"}
                className="w-24"
              >
                {[2, 3, 4, 5, 6, 7, 8, 9, 10].map((n) => (
                  <option key={n} value={n}>
                    {n}
                  </option>
                ))}
              </Select>
            </div>
            <Button
              onClick={onGenerate}
              disabled={state.kind === "starting" || state.kind === "polling"}
              className="gap-2"
            >
              <ProductIcon name="sparkles" size="sm" />
              {state.kind === "ready" ? "Сгенерировать ещё" : "Сгенерировать"}
            </Button>
          </div>
        </div>
      </header>

      <GenerationStatus state={state} />
      {regenError && (
        <p
          role="alert"
          className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive"
        >
          {regenError}
        </p>
      )}
      <GenerationResult
        state={state}
        taskTitle={task.title}
        referenceText={task.original_text}
        viewMode={viewMode}
        onViewModeChange={setViewMode}
        onRegenerate={regenerate}
        onReload={(id) => void reloadVariantSet(id)}
        regeneratingIdx={regeneratingIdx}
      />
    </section>
  );
}

function GenerationStatus({
  state,
}: {
  state: ReturnType<typeof useGenerationFlow>["state"];
}) {
  if (state.kind === "idle") return null;
  if (state.kind === "error") {
    return (
      <p
        role="alert"
        className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive"
      >
        {state.message}
      </p>
    );
  }
  if (state.kind === "ready") {
    const elapsed = state.variantSet.latest_job?.llm_wallclock_ms;
    return (
      <p className="text-xs text-muted-foreground">
        Готово{elapsed ? ` за ${(elapsed / 1000).toFixed(1)} с` : ""}.
      </p>
    );
  }
  if (state.kind === "starting") {
    return (
      <div className="flex items-center gap-3 rounded-md bg-muted/40 px-4 py-3 text-sm">
        <ProductIcon
          name="loader"
          size="sm"
          className="animate-spin text-primary"
        />
        <span>Запускаем генерацию…</span>
      </div>
    );
  }
  if (state.kind === "polling") {
    return (
      <div className="space-y-2 rounded-md bg-muted/40 px-4 py-3 text-sm">
        <div className="flex items-center gap-3">
          <ProductIcon
            name="loader"
            size="sm"
            className="animate-spin text-primary"
          />
          <span className="font-medium">
            {state.currentStep ?? `Генерация: ${state.job?.status ?? "queued"}`}
          </span>
        </div>
        {state.completedSteps.length > 0 && (
          <ul className="space-y-1 pl-5 text-xs text-muted-foreground">
            {state.completedSteps.map((step) => (
              <li key={step} className="flex items-center gap-2">
                <ProductIcon
                  name="circle-check"
                  size="xs"
                  className="text-emerald-600"
                />
                <span>{step}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
    );
  }
  return null;
}

function GenerationResult({
  state,
  taskTitle,
  referenceText,
  viewMode,
  onViewModeChange,
  onRegenerate,
  onReload,
  regeneratingIdx,
}: {
  state: ReturnType<typeof useGenerationFlow>["state"];
  taskTitle: string;
  referenceText: string;
  viewMode: "cards" | "diff";
  onViewModeChange: (mode: "cards" | "diff") => void;
  onRegenerate: ReturnType<typeof useGenerationFlow>["regenerate"];
  onReload: (variantSetId: number) => void;
  regeneratingIdx: number | null;
}) {
  const [shareUrl, setShareUrl] = React.useState<string | null>(null);
  const [shareBusy, setShareBusy] = React.useState(false);

  if (state.kind !== "ready") return null;
  const { variantSet } = state;

  if (variantSet.variants.length === 0) {
    return (
      <p className="rounded-md bg-muted/40 px-4 py-3 text-sm text-muted-foreground">
        Пайплайн отработал, но не вернул вариантов.
      </p>
    );
  }

  const handleShare = async () => {
    setShareBusy(true);
    try {
      const link = await shareApi.create(variantSet.id);
      setShareUrl(link.url);
      await navigator.clipboard.writeText(link.url);
    } catch {
      setShareUrl(null);
    } finally {
      setShareBusy(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-end gap-2">
        <ExportDownloadMenu
          variantSetId={variantSet.id}
          title={taskTitle}
        />
        <Button
          variant="outline"
          size="sm"
          onClick={handleShare}
          disabled={shareBusy}
          className="gap-2"
        >
          <ProductIcon name="share-2" size="sm" />
          {shareBusy ? "Создаём ссылку…" : "Поделиться"}
        </Button>
      </div>
      {shareUrl ? (
        <p className="text-right text-xs text-muted-foreground">
          Ссылка скопирована:{" "}
          <a href={shareUrl} className="underline" target="_blank" rel="noreferrer">
            {shareUrl}
          </a>
        </p>
      ) : null}
      <VerdictHeader variantSet={variantSet} />
      <TrustStrip variantSet={variantSet} />
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex gap-2">
          <Button
            variant={viewMode === "cards" ? "default" : "outline"}
            size="sm"
            className="gap-2"
            onClick={() => onViewModeChange("cards")}
          >
            <ProductIcon name="layout-grid" size="sm" />
            Карточки
          </Button>
          <Button
            variant={viewMode === "diff" ? "default" : "outline"}
            size="sm"
            className="gap-2"
            onClick={() => onViewModeChange("diff")}
          >
            <ProductIcon name="git-compare" size="sm" />
            Эталон vs вариант
          </Button>
        </div>
      </div>
      {viewMode === "diff" ? (
        <VariantDiffView
          variantSet={variantSet}
          referenceText={referenceText}
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {variantSet.variants.map((v) => (
            <VariantCard
              key={v.idx}
              variant={v}
              variantSetId={variantSet.id}
              taskTitle={taskTitle}
              onRegenerate={(idx) => onRegenerate(variantSet.id, idx)}
              onUpdated={() => onReload(variantSet.id)}
              isRegenerating={regeneratingIdx === v.idx}
            />
          ))}
        </div>
      )}
    </div>
  );
}
