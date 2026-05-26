"use client";

import * as React from "react";

import { BeginnerHint } from "@/components/beginner-mode/beginner-hint";
import { ProductIcon } from "@/components/icons/product-icon";
import { Button } from "@/components/ui/button";
import {
  type AnalyzerProfile,
  difficultySummary,
  invariantElements,
  subjectLabel,
  taskTypeLabel,
  variableElements,
} from "@/lib/analyzer-profile-display";

type Props = {
  profile: AnalyzerProfile | null;
  loading: boolean;
  error: string | null;
  onAnalyze: () => void;
  analyzeDisabled?: boolean;
  subjectLabels?: Record<string, string>;
};

export function ReferenceAnalysisPanel({
  profile,
  loading,
  error,
  onAnalyze,
  analyzeDisabled,
  subjectLabels,
}: Props) {
  if (!profile && !loading && !error) {
    return (
      <div className="mt-6 rounded-lg border border-dashed bg-muted/20 p-4">
        <h2 className="text-sm font-semibold">Анализ эталона</h2>
        <p className="mt-1 text-sm text-muted-foreground">
          Перед генерацией система определит предмет, тип задания, что можно
          менять и что должно остаться неизменным.
        </p>
        <Button
          type="button"
          variant="outline"
          size="sm"
          className="mt-3 gap-2"
          onClick={onAnalyze}
          disabled={analyzeDisabled || loading}
        >
          <ProductIcon name="scan-search" size="sm" />
          Проанализировать эталон
        </Button>
      </div>
    );
  }

  return (
    <div className="mt-6 space-y-3 rounded-lg border bg-muted/15 p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h2 className="text-sm font-semibold">Результат анализа эталона</h2>
        <Button
          type="button"
          variant="ghost"
          size="sm"
          className="gap-2 shrink-0"
          onClick={onAnalyze}
          disabled={analyzeDisabled || loading}
        >
          <ProductIcon name="refresh-cw" size="sm" />
          {loading ? "Анализ…" : "Обновить"}
        </Button>
      </div>

      {error ? (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      ) : null}

      {loading && !profile ? (
        <p className="text-sm text-muted-foreground">Запускаем анализатор…</p>
      ) : null}

      {profile ? (
        <BeginnerHint hintId="reference-profile">
          <ProfileGrid profile={profile} subjectLabels={subjectLabels} />
        </BeginnerHint>
      ) : null}
    </div>
  );
}

function ProfileGrid({
  profile,
  subjectLabels,
}: {
  profile: AnalyzerProfile;
  subjectLabels?: Record<string, string>;
}) {
  const variable = variableElements(profile);
  const invariant = invariantElements(profile);

  return (
    <dl className="grid gap-4 sm:grid-cols-2">
      <ProfileItem
        label="Предметная область"
        value={subjectLabel(profile.subject, subjectLabels)}
      />
      <ProfileItem label="Тип задания" value={taskTypeLabel(profile)} />
      <ProfileItem label="Уровень сложности эталона" value={difficultySummary(profile)} />
      <div className="sm:col-span-2">
        <dt className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
          Вариативные элементы
        </dt>
        <dd className="mt-1">
          <TagList items={variable} />
        </dd>
      </div>
      <div className="sm:col-span-2">
        <dt className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
          Инварианты (не менять)
        </dt>
        <dd className="mt-1">
          <TagList items={invariant} variant="invariant" />
        </dd>
      </div>
    </dl>
  );
}

function ProfileItem({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
        {label}
      </dt>
      <dd className="mt-1 text-sm">{value}</dd>
    </div>
  );
}

function TagList({
  items,
  variant = "variable",
}: {
  items: string[];
  variant?: "variable" | "invariant";
}) {
  return (
    <ul className="flex flex-wrap gap-1.5">
      {items.map((item) => (
        <li
          key={item}
          className={
            variant === "invariant"
              ? "rounded-md border border-[hsl(var(--verdict-pass)/0.35)] bg-[hsl(var(--verdict-pass-bg))] px-2 py-0.5 text-xs"
              : "rounded-md border bg-background px-2 py-0.5 text-xs"
          }
        >
          {item}
        </li>
      ))}
    </ul>
  );
}
