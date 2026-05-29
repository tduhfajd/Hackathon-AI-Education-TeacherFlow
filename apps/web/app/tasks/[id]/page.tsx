"use client";

import * as React from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";

import { useAuthGuard } from "@/components/auth/use-auth-guard";
import { AppPage, AppPageContainer } from "@/components/layout/app-page";
import { AppShellNav } from "@/components/layout/app-shell-nav";
import { AppShellTopBar } from "@/components/layout/app-shell-header";
import { ProductIcon } from "@/components/icons/product-icon";
import { Button } from "@/components/ui/button";
import { QualityModePicker, type QualityMode } from "@/components/variants/quality-mode-picker";
import { VariationPresets } from "@/components/variants/variation-presets";
import { LockedFragmentsInput } from "@/components/variants/locked-fragments-input";
import { NumberRangePicker } from "@/components/variants/number-range-picker";
import { VariationStrategyPicker } from "@/components/variants/variation-strategy-picker";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { DeleteTaskButton } from "@/components/tasks/delete-task-button";
import { EditableReferenceBody } from "@/components/tasks/editable-reference-body";
import { EditableTaskTitle } from "@/components/tasks/editable-task-title";
import { ReferenceAnalysisPanel } from "@/components/tasks/reference-analysis-panel";
import { ReferenceMethodicalPanel } from "@/components/methodical/reference-methodical-panel";
import type { AnalyzerProfile } from "@/lib/analyzer-profile-display";
import { AssignToClassButton } from "@/components/classes/assign-class-modal";
import { ExportDownloadMenu } from "@/components/variants/export-download-menu";
import { VariantCard } from "@/components/variants/variant-card";
import { VariantDiffView } from "@/components/variants/variant-diff-view";
import { GenerationProgressRail } from "@/components/variants/generation-status";
import { EquivalenceProofPanel } from "@/components/variants/equivalence-proof";
import { MethodicalCheckPanel } from "@/components/variants/methodical-check-panel";
import { TrustStrip } from "@/components/variants/trust-strip";
import { VerdictHeader } from "@/components/variants/verdict-header";
import { useGenerationFlow } from "@/components/variants/use-generation-flow";
import {
  ApiError,
  tasks as tasksApi,
  variantSets as variantSetsApi,
  DEFAULT_VARIATION_TYPES,
  type NumberRangeParams,
  type Task,
  type VariationType,
} from "@/lib/api-client";
import { isFastQualityMode, variantSetQualityMode } from "@/lib/quality-mode";
import { BeginnerHint } from "@/components/beginner-mode/beginner-hint";
import { useSubjectCatalog } from "@/lib/use-subject-catalog";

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
      <AppPage className="flex items-center justify-center text-muted-foreground">
        Загрузка…
      </AppPage>
    );
  }
  if (authState.kind === "unauthed") return null;

  if (!Number.isFinite(taskId)) {
    return (
      <AppPage>
        <AppPageContainer wide>
          <p className="text-sm text-destructive">Некорректный идентификатор.</p>
        </AppPageContainer>
      </AppPage>
    );
  }

  return (
    <AppPage>
      <AppPageContainer wide>
        <AppShellTopBar>
          <AppShellNav />
        </AppShellTopBar>
        <Link href="/dashboard" className="mb-6 inline-flex shrink-0">
          <Button variant="ghost" size="sm" className="-ml-3 gap-2">
            <ProductIcon name="arrow-left" size="sm" />
            Назад к списку
          </Button>
        </Link>
        <TaskDetailBody taskId={taskId} />
      </AppPageContainer>
    </AppPage>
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
      <GenerationSection task={task} onTaskUpdated={setTask} />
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
  const { labels: subjectLabels } = useSubjectCatalog();
  const [analyzeLoading, setAnalyzeLoading] = React.useState(false);
  const [analyzeError, setAnalyzeError] = React.useState<string | null>(null);

  const runAnalyze = React.useCallback(async () => {
    setAnalyzeLoading(true);
    setAnalyzeError(null);
    try {
      const res = await tasksApi.analyze(task.id, { fixture_id: `user-${task.id}` });
      onTaskUpdated({
        ...task,
        analyzed_profile: res.analyzed_profile,
      });
    } catch (err) {
      const msg =
        err instanceof ApiError ? err.message : "Не удалось проанализировать эталон.";
      setAnalyzeError(msg);
    } finally {
      setAnalyzeLoading(false);
    }
  }, [onTaskUpdated, task]);

  const profile = (task.analyzed_profile ?? null) as AnalyzerProfile | null;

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
      <BeginnerHint hintId="reference-analyze">
        <ReferenceAnalysisPanel
          profile={profile}
          loading={analyzeLoading}
          error={analyzeError}
          onAnalyze={() => void runAnalyze()}
          subjectLabels={subjectLabels}
        />
      </BeginnerHint>
      <div className="mt-4">
        <ReferenceMethodicalPanel
          taskId={task.id}
          initialAdvice={task.methodical_advice}
          fixtureId={`user-${task.id}`}
        />
      </div>
    </section>
  );
}

function GenerationSection({
  task,
  onTaskUpdated,
}: {
  task: Task;
  onTaskUpdated: (task: Task) => void;
}) {
  const [nVariants, setNVariants] = React.useState(3);
  const [qualityMode, setQualityMode] = React.useState<QualityMode>("full");
  const [variationTypes, setVariationTypes] = React.useState<VariationType[]>(
    () => [...DEFAULT_VARIATION_TYPES]
  );
  const [requireUniqueAnswers, setRequireUniqueAnswers] = React.useState(true);
  const [lockedFragments, setLockedFragments] = React.useState<string[]>([]);
  const [numberRange, setNumberRange] = React.useState<NumberRangeParams | null>(
    null
  );
  const [viewMode, setViewMode] = React.useState<"cards" | "diff">("cards");
  const {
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
  } =
    useGenerationFlow();

  const fixture = `user-${task.id}`;

  React.useEffect(() => {
    void loadLatestForTask(task.id);
  }, [loadLatestForTask, task.id]);

  React.useEffect(() => {
    if (state.kind !== "ready" || !state.variantSet.profile) return;
    if (task.analyzed_profile) return;
    onTaskUpdated({
      ...task,
      analyzed_profile: state.variantSet.profile,
    });
  }, [state, task, onTaskUpdated]);

  const onGenerate = () => {
    void start({
      task_id: task.id,
      n_variants: nVariants,
      fixture_id: fixture,
      variation_types: variationTypes,
      quality_mode: qualityMode,
      require_unique_answers: requireUniqueAnswers,
      locked_fragments: lockedFragments,
      number_range: numberRange,
    });
  };

  const controlsDisabled = state.kind === "starting" || state.kind === "polling";

  return (
    <section className="space-y-6">
      <header className="space-y-4">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <h2 className="text-xl font-semibold">Сгенерированные варианты</h2>
            <p className="mt-1 text-sm text-muted-foreground">
              В полном режиме — анализатор и судьи по сложности, структуре и
              уникальности. В быстром — черновик с детерминированными проверками.
            </p>
          </div>
          <div className="flex shrink-0 items-end gap-3">
            <BeginnerHint hintId="n-variants" layout="inline">
              <div className="space-y-1">
                <Label htmlFor="n_variants" className="text-xs">
                  Количество
                </Label>
                <Select
                  id="n_variants"
                  value={String(nVariants)}
                  onChange={(e) => setNVariants(Number(e.target.value))}
                  disabled={controlsDisabled}
                  className="w-24"
                >
                  {[2, 3, 4, 5, 6, 7, 8, 9, 10].map((n) => (
                    <option key={n} value={n}>
                      {n}
                    </option>
                  ))}
                </Select>
              </div>
            </BeginnerHint>
            <BeginnerHint hintId="generate" layout="inline">
              <Button
                onClick={onGenerate}
                disabled={controlsDisabled}
                className="gap-2"
              >
                <ProductIcon name="sparkles" size="sm" />
                {state.kind === "ready" ? "Сгенерировать ещё" : "Сгенерировать"}
              </Button>
            </BeginnerHint>
          </div>
        </div>
        <BeginnerHint hintId="quality-mode">
          <QualityModePicker
            value={qualityMode}
            onChange={setQualityMode}
            disabled={controlsDisabled}
          />
        </BeginnerHint>
        <BeginnerHint hintId="variation-presets">
          <VariationPresets
            value={variationTypes}
            onChange={setVariationTypes}
            disabled={controlsDisabled}
          />
        </BeginnerHint>
        <BeginnerHint hintId="variation-strategies">
          <VariationStrategyPicker
            value={variationTypes}
            onChange={setVariationTypes}
            disabled={controlsDisabled}
          />
        </BeginnerHint>
        <BeginnerHint hintId="number-range">
          <NumberRangePicker
            value={numberRange}
            onChange={setNumberRange}
            disabled={controlsDisabled}
          />
        </BeginnerHint>
        <BeginnerHint hintId="locked-fragments">
          <LockedFragmentsInput
            value={lockedFragments}
            onChange={setLockedFragments}
            referenceText={task.original_text}
            disabled={controlsDisabled}
          />
        </BeginnerHint>
        <BeginnerHint hintId="unique-answers">
        <label className="flex cursor-pointer items-start gap-2.5 rounded-lg border border-border bg-card px-3 py-2.5">
          <input
            type="checkbox"
            className="mt-0.5 size-4 shrink-0 accent-primary"
            checked={requireUniqueAnswers}
            disabled={controlsDisabled}
            onChange={(e) => setRequireUniqueAnswers(e.target.checked)}
          />
          <span className="space-y-0.5">
            <span className="block text-sm font-medium text-foreground">
              Требовать разные ответы у вариантов
            </span>
            <span className="block text-[11px] leading-snug text-muted-foreground">
              Если снять галочку, совпадение ответов не отправит вариант на
              автоматический repair (дубликаты формулировок по-прежнему
              проверяются).
            </span>
          </span>
        </label>
        </BeginnerHint>
      </header>

      <BeginnerHint hintId="generation-progress">
        <GenerationStatus state={state} />
      </BeginnerHint>
      {regenError && (
        <p
          role="alert"
          className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive"
        >
          {regenError}
        </p>
      )}
      {deleteError && (
        <p
          role="alert"
          className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive"
        >
          {deleteError}
        </p>
      )}
      <GenerationResult
        state={state}
        taskId={task.id}
        taskTitle={task.title}
        taskSubject={task.subject}
        referenceText={task.original_text}
        referenceTextHtml={task.original_text_html}
        viewMode={viewMode}
        onViewModeChange={setViewMode}
        onRegenerate={regenerate}
        onDelete={deleteVariant}
        onReload={(id) => void reloadVariantSet(id)}
        regeneratingIdx={regeneratingIdx}
        deletingIdx={deletingIdx}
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
    const job = state.variantSet.latest_job;
    const elapsed = job?.llm_wallclock_ms;
    const calls = job?.llm_calls_total;
    const skipped = job?.llm_calls_skipped;
    const tokens = job?.llm_tokens_total;
    const llmNote =
      calls != null && calls > 0
        ? ` · ${calls} вызовов LLM${skipped ? ` (${skipped} без LLM)` : ""}`
        : "";
    const tokensNote =
      tokens != null && tokens > 0
        ? ` · ${tokens.toLocaleString("ru-RU")} токенов`
        : "";
    return (
      <p className="text-xs text-muted-foreground">
        Готово
        {elapsed ? ` за ${(elapsed / 1000).toFixed(1)} с` : ""}
        {llmNote}
        {tokensNote}.
      </p>
    );
  }
  if (state.kind === "starting" || state.kind === "polling") {
    return (
      <GenerationProgressRail
        currentStepKey={
          state.kind === "polling" ? state.currentStepKey : "analyze"
        }
        currentStep={
          state.kind === "polling"
            ? state.currentStep
            : "Запускаем генерацию…"
        }
        completedStepKeys={
          state.kind === "polling" ? state.completedStepKeys : []
        }
      />
    );
  }
  return null;
}

function GenerationResult({
  state,
  taskId,
  taskTitle,
  taskSubject,
  referenceText,
  referenceTextHtml,
  viewMode,
  onViewModeChange,
  onRegenerate,
  onDelete,
  onReload,
  regeneratingIdx,
  deletingIdx,
}: {
  state: ReturnType<typeof useGenerationFlow>["state"];
  taskId: number;
  taskTitle: string;
  taskSubject: string;
  referenceText: string;
  referenceTextHtml?: string | null;
  viewMode: "cards" | "diff";
  onViewModeChange: (mode: "cards" | "diff") => void;
  onRegenerate: ReturnType<typeof useGenerationFlow>["regenerate"];
  onDelete: ReturnType<typeof useGenerationFlow>["deleteVariant"];
  onReload: (variantSetId: number) => void;
  regeneratingIdx: number | null;
  deletingIdx: number | null;
}) {
  const variantSet =
    state.kind === "ready"
      ? state.variantSet
      : state.kind === "polling"
        ? state.draftVariantSet
        : null;

  if (variantSet === null) return null;
  const exportReady = state.kind === "ready";

  const qualityMode = variantSetQualityMode(variantSet);
  const fastMode = isFastQualityMode(qualityMode);

  if (variantSet.variants.length === 0) {
    return (
      <p className="rounded-md bg-muted/40 px-4 py-3 text-sm text-muted-foreground">
        Пайплайн отработал, но не вернул вариантов.
      </p>
    );
  }

  return (
    <div className="space-y-4">
      {state.kind === "polling" ? (
        <p className="rounded-md border border-dashed bg-muted/30 px-3 py-2 text-sm text-muted-foreground">
          Черновики вариантов готовы — идёт проверка качества. Экспорт и
          «Поделиться» на карточках появятся после завершения.
        </p>
      ) : null}
      <div className="flex flex-wrap items-center justify-end gap-2">
        {exportReady ? (
          <>
            <BeginnerHint hintId="assign-class" layout="inline">
              <AssignToClassButton variantSetId={variantSet.id} />
            </BeginnerHint>
            <BeginnerHint hintId="present-screen" layout="inline">
              <Link href={`/tasks/${taskId}/present`} target="_blank">
                <Button variant="outline" size="sm" className="gap-2">
                  <ProductIcon name="layout-grid" size="sm" />
                  На экран
                </Button>
              </Link>
            </BeginnerHint>
          </>
        ) : null}
        <BeginnerHint hintId="export-menu" layout="inline">
          <ExportDownloadMenu
            variantSetId={variantSet.id}
            title={taskTitle}
            disabled={!exportReady}
          />
        </BeginnerHint>
      </div>
      {exportReady ? (
        <>
          <BeginnerHint hintId="verdict-header">
            <VerdictHeader variantSet={variantSet} />
          </BeginnerHint>
          <BeginnerHint hintId="trust-strip">
            <TrustStrip variantSet={variantSet} />
          </BeginnerHint>
          <BeginnerHint hintId="equivalence-proof">
            <EquivalenceProofPanel variantSet={variantSet} />
          </BeginnerHint>
          <MethodicalCheckPanel
            variantSetId={variantSet.id}
            taskSubject={taskSubject}
            initialAdvice={variantSet.methodical_advice}
            fixtureId={`user-${taskId}`}
          />
        </>
      ) : null}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex gap-2">
          <BeginnerHint hintId="view-cards" layout="inline">
            <Button
              variant={viewMode === "cards" ? "default" : "outline"}
              size="sm"
              className="gap-2"
              onClick={() => onViewModeChange("cards")}
            >
              <ProductIcon name="layout-grid" size="sm" />
              Карточки
            </Button>
          </BeginnerHint>
          <BeginnerHint hintId="view-diff" layout="inline">
            <Button
              variant={viewMode === "diff" ? "default" : "outline"}
              size="sm"
              className="gap-2"
              onClick={() => onViewModeChange("diff")}
            >
              <ProductIcon name="git-compare" size="sm" />
              Сравнение
            </Button>
          </BeginnerHint>
        </div>
      </div>
      {viewMode === "diff" ? (
        <VariantDiffView
          variantSet={variantSet}
          referenceText={referenceText}
          referenceTextHtml={referenceTextHtml}
          fastMode={fastMode}
        />
      ) : (
        <div id="variant-cards" className="grid gap-4 md:grid-cols-2">
          {variantSet.variants.map((v) => (
            <VariantCard
              key={v.idx}
              variant={v}
              taskId={taskId}
              variantSetId={variantSet.id}
              taskTitle={taskTitle}
              onRegenerate={
                exportReady
                  ? (idx) => onRegenerate(variantSet.id, idx)
                  : undefined
              }
              onDelete={
                exportReady
                  ? (idx) => void onDelete(variantSet.id, idx)
                  : undefined
              }
              onUpdated={() => onReload(variantSet.id)}
              isRegenerating={regeneratingIdx === v.idx}
              isDeleting={deletingIdx === v.idx}
              canDelete={variantSet.variants.length > 2}
              isJudging={!exportReady}
              exportReady={exportReady}
              fastMode={fastMode}
            />
          ))}
        </div>
      )}
    </div>
  );
}
