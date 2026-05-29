"use client";

import * as React from "react";

import {
  AXIS_HINTS,
  AXIS_TOLERANCE,
  axesForSubject,
  axisValueLabel,
  normalizeProfileToAxes,
} from "./fingerprint-utils";
import type { EvaluationModel } from "./parse-evaluation";

interface Props {
  model: EvaluationModel;
}

const REF_COLOR = "hsl(var(--verdict-pass))";
const VARIANT_COLOR = "hsl(var(--primary))";

function clamp01(x: number): number {
  return Math.min(Math.max(x, 0), 1);
}

export function DifficultyFingerprint({ model }: Props) {
  const axes = axesForSubject(model.subject);
  const refValues = model.referenceProfile
    ? normalizeProfileToAxes(model.referenceProfile, axes)
    : null;

  const variantsWithProfile = model.variants.filter((v) => v.profile != null);
  const variantSeries = variantsWithProfile.map((v) => ({
    idx: v.idx,
    values: normalizeProfileToAxes(v.profile, axes),
  }));

  if (axes.length === 0 || variantSeries.length === 0) {
    return (
      <p className="text-xs text-muted-foreground">
        Отпечаток сложности недоступен — перегенерируйте набор в полном режиме.
      </p>
    );
  }

  // Per-axis: how many variants land outside the эталон tolerance band.
  const perAxis = axes.map((axis, i) => {
    const refT = refValues ? refValues[i] : null;
    const offCount =
      refT == null
        ? 0
        : variantSeries.filter((s) => Math.abs(s.values[i] - refT) > AXIS_TOLERANCE)
            .length;
    return {
      axis,
      refT,
      offCount,
      matched: refT != null && offCount === 0,
      refLabel: axisValueLabel(axis.id, model.referenceProfile),
      variantTs: variantSeries.map((s) => s.values[i]),
    };
  });

  const alignedAxes = perAxis.filter((p) => p.matched).length;
  const comparable = refValues != null;
  const allAligned = comparable && alignedAxes === axes.length;

  return (
    <div className="space-y-3">
      {/* Legend — tells the reader what the marks mean before they read the rows. */}
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-muted-foreground">
        <span className="inline-flex items-center gap-1.5">
          <span
            className="inline-block size-2 rotate-45"
            style={{ background: REF_COLOR }}
          />
          эталон
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span
            className="inline-block size-2 rounded-full"
            style={{ background: VARIANT_COLOR }}
          />
          вариант
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span
            className="inline-block h-2 w-4 rounded-full"
            style={{ background: "hsl(var(--verdict-pass) / 0.22)" }}
          />
          допустимое отклонение
        </span>
      </div>

      <ul className="space-y-2.5">
        {perAxis.map((p) => {
          const bandLeft = p.refT != null ? clamp01(p.refT - AXIS_TOLERANCE) : 0;
          const bandRight = p.refT != null ? clamp01(p.refT + AXIS_TOLERANCE) : 0;
          return (
            <li
              key={p.axis.id}
              className="space-y-1"
              aria-label={`Ось ${p.axis.label}: эталон ${p.refLabel}, ${
                p.matched ? "варианты совпадают" : `${p.offCount} вне зоны`
              }`}
            >
              <div className="flex items-baseline justify-between gap-2">
                <span className="text-xs font-medium text-foreground">
                  {p.axis.label}{" "}
                  <span className="font-normal text-muted-foreground">
                    · {AXIS_HINTS[p.axis.id]}
                  </span>
                </span>
                {p.refT == null ? (
                  <span className="text-[10px] text-muted-foreground">нет эталона</span>
                ) : p.matched ? (
                  <span className="inline-flex items-center gap-1 rounded-full bg-[hsl(var(--verdict-pass)/0.12)] px-1.5 py-0.5 text-[10px] font-medium text-[hsl(var(--verdict-pass))]">
                    ✓ совпадает
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/12 px-1.5 py-0.5 text-[10px] font-medium text-amber-600 dark:text-amber-400">
                    ⚠ {p.offCount} вне зоны
                  </span>
                )}
              </div>

              <div className="relative h-4">
                {/* baseline track */}
                <div className="absolute inset-x-0 top-1/2 h-px -translate-y-1/2 bg-border" />
                {/* tolerance band around эталон */}
                {p.refT != null && (
                  <div
                    className="absolute top-1/2 h-2 -translate-y-1/2 rounded-full"
                    style={{
                      left: `${bandLeft * 100}%`,
                      width: `${(bandRight - bandLeft) * 100}%`,
                      background: "hsl(var(--verdict-pass) / 0.22)",
                    }}
                  />
                )}
                {/* variant dots */}
                {p.variantTs.map((t, vi) => (
                  <span
                    key={vi}
                    className="absolute top-1/2 size-2 -translate-x-1/2 -translate-y-1/2 rounded-full ring-1 ring-card"
                    style={{
                      left: `${clamp01(t) * 100}%`,
                      background: VARIANT_COLOR,
                      opacity: 0.75,
                    }}
                  />
                ))}
                {/* эталон marker on top */}
                {p.refT != null && (
                  <span
                    className="absolute top-1/2 size-2.5 -translate-x-1/2 -translate-y-1/2 rotate-45 ring-1 ring-card"
                    style={{ left: `${p.refT * 100}%`, background: REF_COLOR }}
                  />
                )}
              </div>

              <div className="text-[11px] text-muted-foreground">
                Эталон:{" "}
                <span className="font-medium text-foreground/80">{p.refLabel}</span>
              </div>
            </li>
          );
        })}
      </ul>

      <p className="text-xs text-foreground/80">
        {!comparable ? (
          <>
            Профиль эталона недоступен — показаны только позиции вариантов. Чтобы
            увидеть зону соответствия, проанализируйте эталон и перегенерируйте
            набор.
          </>
        ) : allAligned ? (
          <>
            Все {variantSeries.length} из {model.total} вариантов попали в зону
            эталона по всем {axes.length} осям — сложность сохранена.
          </>
        ) : (
          <>
            Совпадение по {alignedAxes} из {axes.length} осей. Где стоит «вне зоны» —
            вариант отклонился от уровня эталона; проверьте эти задания вручную.
          </>
        )}
      </p>
    </div>
  );
}
