"use client";

import * as React from "react";

import { subjects as subjectsApi, type CatalogSubject } from "@/lib/api-client";
import { buildSubjectLabelMap } from "@/lib/subject-catalog-ui";

export function useSubjectCatalog() {
  const [subjects, setSubjects] = React.useState<CatalogSubject[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    subjectsApi
      .catalog()
      .then((data) => {
        if (cancelled) return;
        const sorted = [...data.subjects].sort((a, b) =>
          a.label.localeCompare(b.label, "ru")
        );
        setSubjects(sorted);
      })
      .catch(() => {
        if (!cancelled) {
          setError("Не удалось загрузить каталог предметов.");
          setSubjects([]);
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const labels = React.useMemo(
    () => buildSubjectLabelMap(subjects),
    [subjects]
  );

  return { subjects, labels, loading, error };
}
