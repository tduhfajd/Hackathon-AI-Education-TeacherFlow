"use client";

import type { ReactNode } from "react";
import Link from "next/link";

import { ProductIcon } from "@/components/icons/product-icon";
import type { StatsSummary } from "@/lib/api-client";
import type { ProductIconName } from "@/lib/product-icons";
import {
  buildSummaryInsight,
  formatCount,
  formatKeepRate,
  qualityHint,
} from "@/lib/stats-present";
import { cn } from "@/lib/utils";

function StatsSection({
  title,
  description,
  children,
}: {
  title: string;
  description: string;
  children: ReactNode;
}) {
  return (
    <section className="space-y-4">
      <div>
        <h2 className="text-lg font-semibold text-foreground">{title}</h2>
        <p className="mt-1 text-sm text-muted-foreground">{description}</p>
      </div>
      {children}
    </section>
  );
}

function MetricCard({
  icon,
  label,
  value,
  hint,
  accent,
}: {
  icon: ProductIconName;
  label: string;
  value: string;
  hint: string;
  accent?: "default" | "success";
}) {
  return (
    <div
      className={cn(
        "flex gap-4 rounded-lg border bg-card p-5 shadow-sm",
        accent === "success" &&
          "border-[hsl(var(--verdict-pass)/0.35)] bg-[hsl(var(--verdict-pass-bg)/0.5)]",
      )}
    >
      <div
        className={cn(
          "flex size-10 shrink-0 items-center justify-center rounded-md bg-muted",
          accent === "success" && "bg-[hsl(var(--verdict-pass-bg))]",
        )}
      >
        <ProductIcon
          name={icon}
          size="md"
          className={
            accent === "success"
              ? "text-[hsl(var(--verdict-pass))]"
              : "text-primary"
          }
        />
      </div>
      <div className="min-w-0 flex-1">
        <p className="text-sm font-medium text-foreground">{label}</p>
        <p className="mt-1 text-2xl font-semibold tabular-nums tracking-tight">
          {value}
        </p>
        <p className="mt-1.5 text-xs leading-relaxed text-muted-foreground">
          {hint}
        </p>
      </div>
    </div>
  );
}

function StatsEmptyState() {
  return (
    <div className="rounded-lg border border-dashed border-border bg-muted/20 px-6 py-10 text-center">
      <ProductIcon
        name="clipboard-list"
        size="md"
        className="mx-auto text-muted-foreground"
      />
      <p className="mt-4 text-base font-medium text-foreground">
        Здесь будет ваша сводка
      </p>
      <p className="mx-auto mt-2 max-w-md text-sm text-muted-foreground">
        Создайте эталонное задание, сгенерируйте варианты и при необходимости
        скачайте PDF — цифры появятся автоматически.
      </p>
      <Link
        href="/dashboard"
        className="mt-6 inline-flex h-10 items-center justify-center gap-2 rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
      >
        <ProductIcon name="plus" size="sm" />
        Перейти к рабочему столу
      </Link>
    </div>
  );
}

function QualityBlock({ data }: { data: StatsSummary }) {
  const quality = formatKeepRate(data.avg_keep_rate);

  return (
    <StatsSection
      title="Качество последних генераций"
      description="Насколько варианты сразу подходят для урока — без ручной доработки. Считается по последним 50 успешным генерациям."
    >
      <div className="rounded-lg border bg-card p-5 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex gap-4">
            <div className="flex size-10 shrink-0 items-center justify-center rounded-md bg-[hsl(var(--verdict-pass-bg))]">
              <ProductIcon
                name="shield-check"
                size="md"
                className="text-[hsl(var(--verdict-pass))]"
              />
            </div>
            <div>
              <p className="text-sm font-medium text-foreground">
                Вариантов «можно принять» с первого раза
              </p>
              <p className="mt-1 text-3xl font-semibold tabular-nums">
                {quality.label}
              </p>
            </div>
          </div>
        </div>

        {quality.hasData && quality.percent != null ? (
          <div className="mt-5 space-y-2">
            <div
              className="h-2.5 overflow-hidden rounded-full bg-muted"
              role="presentation"
            >
              <div
                className="h-full rounded-full bg-[hsl(var(--verdict-pass))] transition-[width]"
                style={{ width: `${quality.percent}%` }}
              />
            </div>
            <p className="text-xs text-muted-foreground">
              0% — все варианты потребовали внимания · 100% — все сразу готовы
            </p>
          </div>
        ) : null}

        <p className="mt-4 text-sm leading-relaxed text-muted-foreground">
          {qualityHint(quality.percent)}
        </p>
        <p className="mt-3 text-xs text-muted-foreground">
          Подробнее о метках на карточках — в{" "}
          <Link
            href="/help/variants"
            className="text-primary underline-offset-2 hover:underline"
          >
            справке «Карточки вариантов»
          </Link>
          .
        </p>
      </div>
    </StatsSection>
  );
}

export function TeacherStatsDashboard({ data }: { data: StatsSummary }) {
  const insight = buildSummaryInsight(data);
  const isEmpty = data.tasks_count === 0;

  return (
    <div className="mt-8 space-y-10">
      <div className="rounded-lg border border-border bg-muted/30 px-4 py-4 text-sm leading-relaxed text-muted-foreground">
        <p className="text-foreground">{insight}</p>
        <p className="mt-2">
          Это сводка <strong className="font-medium text-foreground">вашей работы</strong>{" "}
          в сервисе, а не успеваемость или оценки учеников.
        </p>
      </div>

      {isEmpty ? (
        <StatsEmptyState />
      ) : (
        <>
          <StatsSection
            title="Ваши материалы"
            description="Что уже сохранено в аккаунте — эталоны и наборы сгенерированных вариантов."
          >
            <div className="grid gap-4 sm:grid-cols-2">
              <MetricCard
                icon="clipboard-list"
                label="Учебных заданий"
                value={formatCount(data.tasks_count)}
                hint="Исходные условия, с которых вы запускали генерацию"
              />
              <MetricCard
                icon="layout-grid"
                label="Наборов вариантов"
                value={formatCount(data.variant_sets_count)}
                hint="Каждый запуск «Сгенерировать» — отдельный набор"
              />
            </div>
          </StatsSection>

          <StatsSection
            title="Генерация и раздача"
            description="Сколько раз вы пользовались сервисом для подготовки контрольных и материалов классу."
          >
            <div className="grid gap-4 sm:grid-cols-2">
              <MetricCard
                icon="sparkles"
                label="Успешных генераций"
                value={formatCount(data.generations_completed)}
                hint="Завершились без ошибки — варианты можно просматривать"
              />
              <MetricCard
                icon="download"
                label="Файлов для класса"
                value={formatCount(data.exports_count)}
                hint="Скачивания PDF, Word или архива с вариантами"
              />
            </div>
          </StatsSection>

          {data.generations_completed > 0 ? <QualityBlock data={data} /> : null}
        </>
      )}

      <p className="text-sm text-muted-foreground">
        Нужна подсказка по цифрам? Откройте{" "}
        <Link href="/help/stats" className="text-primary hover:underline">
          раздел справки «Статистика»
        </Link>
        .
      </p>
    </div>
  );
}
