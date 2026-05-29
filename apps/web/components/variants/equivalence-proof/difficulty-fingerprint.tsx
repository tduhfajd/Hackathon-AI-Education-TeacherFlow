"use client";

import * as React from "react";

import {
  axesForSubject,
  normalizeProfileToAxes,
  type FingerprintSeries,
} from "./fingerprint-utils";
import type { EvaluationModel } from "./parse-evaluation";

const WIDTH = 360;
const HEIGHT = 200;
const PAD = { top: 16, right: 12, bottom: 36, left: 12 };

interface Props {
  model: EvaluationModel;
}

function buildSeries(model: EvaluationModel): FingerprintSeries[] {
  const axes = axesForSubject(model.subject);
  const out: FingerprintSeries[] = [];
  if (model.referenceProfile) {
    out.push({
      key: "ref",
      label: "Эталон",
      isReference: true,
      values: normalizeProfileToAxes(model.referenceProfile, axes),
    });
  }
  for (const v of model.variants) {
    if (!v.profile) continue;
    out.push({
      key: `v-${v.idx}`,
      label: `Вариант ${v.idx + 1}`,
      isReference: false,
      values: normalizeProfileToAxes(v.profile, axes),
    });
  }
  return out;
}

export function DifficultyFingerprint({ model }: Props) {
  const axes = axesForSubject(model.subject);
  const series = buildSeries(model);
  const plotW = WIDTH - PAD.left - PAD.right;
  const plotH = HEIGHT - PAD.top - PAD.bottom;

  if (axes.length === 0 || series.length === 0) {
    return (
      <p className="text-xs text-muted-foreground">
        Отпечаток сложности недоступен — перегенерируйте набор в полном режиме.
      </p>
    );
  }

  const xAt = (i: number) =>
    PAD.left + (axes.length <= 1 ? plotW / 2 : (i / (axes.length - 1)) * plotW);

  const yAt = (t: number) => PAD.top + (1 - t) * plotH;

  const linePoints = (values: number[]) =>
    values.map((t, i) => `${xAt(i)},${yAt(t)}`).join(" ");

  const profilesWithData = model.variants.filter((v) => v.profile).length;
  const aligned =
    profilesWithData > 0 &&
    series.length > 1 &&
    series
      .slice(1)
      .every(
        (s) =>
          s.values.length === series[0].values.length &&
          s.values.every((v, i) => Math.abs(v - series[0].values[i]) < 0.08),
      );

  return (
    <div className="space-y-2">
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        className="w-full max-w-md text-foreground"
        role="img"
        aria-label="Отпечаток сложности: профили вариантов наложены на эталон"
      >
        {axes.map((axis, i) => (
          <g key={axis.id}>
            <line
              x1={xAt(i)}
              y1={PAD.top}
              x2={xAt(i)}
              y2={PAD.top + plotH}
              stroke="currentColor"
              strokeOpacity={0.15}
            />
            <text
              x={xAt(i)}
              y={HEIGHT - 8}
              textAnchor="middle"
              className="fill-muted-foreground text-[9px]"
            >
              {axis.label}
            </text>
          </g>
        ))}
        {series.map((s) => (
          <polyline
            key={s.key}
            points={linePoints(s.values)}
            fill="none"
            stroke={
              s.isReference
                ? "hsl(var(--verdict-pass))"
                : "hsl(var(--primary))"
            }
            strokeWidth={s.isReference ? 2.5 : 1.25}
            strokeDasharray={s.isReference ? "6 3" : undefined}
            strokeOpacity={s.isReference ? 1 : 0.55}
          />
        ))}
      </svg>
      <p className="text-xs text-foreground/80">
        {aligned ? (
          <>
            Линии совпадают — сложность сохранена по всем осям (
            {profilesWithData} из {model.total} вариантов с профилем).
          </>
        ) : (
          <>
            Наложение профилей эталона и вариантов: чем ближе линии, тем равнее
            сложность. Профиль есть у {profilesWithData} из {model.total}.
          </>
        )}
      </p>
    </div>
  );
}
