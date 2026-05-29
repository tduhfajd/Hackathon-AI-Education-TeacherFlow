import type {
  MaterialScope,
  MaterialType,
  MethodicalOverall,
} from "@/lib/api-client";

export const MATERIAL_TYPE_LABELS: Record<MaterialType, string> = {
  methodichka: "Методичка",
  rabochaya_programma: "Рабочая программа",
  ktp: "КТП",
  criteria: "Критерии оценивания",
  demoversiya: "Демоверсия",
  trebovaniya: "Школьные требования",
  custom: "Свои примеры",
};

export const MATERIAL_TYPE_OPTIONS: { value: MaterialType; label: string }[] =
  (Object.keys(MATERIAL_TYPE_LABELS) as MaterialType[]).map((value) => ({
    value,
    label: MATERIAL_TYPE_LABELS[value],
  }));

export const SCOPE_LABELS: Record<MaterialScope, string> = {
  general: "Общий",
  subject: "По предмету",
};

export function materialTypeLabel(value: string): string {
  return MATERIAL_TYPE_LABELS[value as MaterialType] ?? value;
}

export function scopeLabel(value: string): string {
  return SCOPE_LABELS[value as MaterialScope] ?? value;
}

export const OVERALL_LABELS: Record<MethodicalOverall, string> = {
  aligned: "Соответствует",
  minor_issues: "Есть замечания",
};
