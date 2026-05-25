import type { CatalogSubject, RequiredStatus } from "@/lib/api-client";

/** Subjects with full goldset / demo pipeline quality (hackathon scope). */
export const DEMO_SUBJECT_SLUGS = new Set(["math", "english"]);

export const SUBJECT_GROUP_ORDER: RequiredStatus[] = [
  "required",
  "required_transition",
  "conditional",
  "profile_or_choice",
];

export const SUBJECT_GROUP_LABELS: Record<RequiredStatus, string> = {
  required: "Обязательные",
  required_transition: "Переходный период",
  conditional: "По выбору школы",
  profile_or_choice: "Профиль / на выбор",
};

export function subjectAvailableInGrade(
  entry: CatalogSubject,
  grade: number
): boolean {
  if (entry.grades.includes(grade)) return true;
  return entry.courses.some((c) => c.grades.includes(grade));
}

export function coursesForGrade(
  entry: CatalogSubject,
  grade: number
): CatalogSubject["courses"] {
  return entry.courses.filter((c) => c.grades.includes(grade));
}

export function filterCatalogSubjects(
  subjects: CatalogSubject[],
  query: string
): CatalogSubject[] {
  const q = query.trim().toLowerCase();
  if (!q) return subjects;
  return subjects.filter(
    (s) =>
      s.label.toLowerCase().includes(q) || s.slug.toLowerCase().includes(q)
  );
}

export function groupCatalogSubjects(
  subjects: CatalogSubject[]
): Map<RequiredStatus, CatalogSubject[]> {
  const groups = new Map<RequiredStatus, CatalogSubject[]>();
  for (const key of SUBJECT_GROUP_ORDER) {
    groups.set(key, []);
  }
  for (const s of subjects) {
    const bucket = groups.get(s.required_status);
    if (bucket) bucket.push(s);
  }
  for (const [, list] of groups) {
    list.sort((a, b) => a.label.localeCompare(b.label, "ru"));
  }
  return groups;
}

export function buildSubjectLabelMap(
  subjects: CatalogSubject[]
): Record<string, string> {
  const map: Record<string, string> = {
    unknown: "Не определён",
    math: "Математика",
    english: "Английский язык",
  };
  for (const s of subjects) {
    map[s.slug] = s.label;
    for (const alias of s.legacy_aliases ?? []) {
      map[alias] = s.label;
    }
  }
  return map;
}

export function resolveSubjectLabel(
  slug: string | undefined,
  labels: Record<string, string>
): string {
  if (!slug) return "—";
  return labels[slug] ?? slug;
}

export function conditionalSubjectHint(): string {
  return "Доступно при выборе школы, родителей или учебного профиля.";
}

/** Contextual hint under subject select (ORKSE, native language, conditional). */
export function subjectSelectionHint(
  entry: Pick<CatalogSubject, "slug" | "required_status"> | undefined
): string | null {
  if (!entry) return null;
  if (entry.slug === "orkse") {
    return "ОРКСЭ обычно в 4 классе; проверьте, что предмет есть в программе вашей школы.";
  }
  if (
    entry.slug === "native_language" ||
    entry.slug === "native_literary_reading" ||
    entry.slug === "native_literature"
  ) {
    return (
      "Родной язык и родная литература — по выбору школы и языка обучения; " +
      "генерация использует policy language_native."
    );
  }
  if (entry.required_status === "conditional") {
    return conditionalSubjectHint();
  }
  return null;
}

export function betaSubjectSuffix(
  entry: Pick<CatalogSubject, "slug" | "method_family">,
  validatedFamilies: ReadonlySet<string>
): string {
  if (DEMO_SUBJECT_SLUGS.has(entry.slug)) return "";
  if (validatedFamilies.has(entry.method_family)) return "";
  return " (бета)";
}
