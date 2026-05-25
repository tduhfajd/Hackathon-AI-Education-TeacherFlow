"use client";

import * as React from "react";

import {
  subjects as subjectsApi,
  type CatalogSubject,
} from "@/lib/api-client";
import {
  coursesForGrade,
  DEMO_SUBJECT_SLUGS,
  filterCatalogSubjects,
  subjectAvailableInGrade,
  subjectSelectionHint,
} from "@/lib/subject-catalog-ui";
import { usePublicConfig } from "@/lib/use-public-config";

export function useSubjectCatalogSelection(
  gradeLevel: number,
  options?: { initialSubject?: string }
) {
  const { config: publicConfig, loading: publicConfigLoading } = usePublicConfig();
  const [catalogSubjects, setCatalogSubjects] = React.useState<CatalogSubject[]>(
    []
  );
  const [catalogLoading, setCatalogLoading] = React.useState(true);
  const [catalogError, setCatalogError] = React.useState<string | null>(null);
  const [subjectSearch, setSubjectSearch] = React.useState("");
  const [subject, setSubject] = React.useState(
    options?.initialSubject ?? "math"
  );
  const [courseSlug, setCourseSlug] = React.useState("");

  React.useEffect(() => {
    if (publicConfigLoading || !publicConfig.subject_catalog_enabled) {
      return;
    }
    let cancelled = false;
    setCatalogLoading(true);
    setCatalogError(null);
    subjectsApi
      .catalog(gradeLevel)
      .then((data) => {
        if (cancelled) return;
        const available = data.subjects.filter((s) =>
          subjectAvailableInGrade(s, gradeLevel)
        );
        setCatalogSubjects(available);
        if (!available.some((s) => s.slug === subject)) {
          setSubject(available[0]?.slug ?? "math");
          setCourseSlug("");
        }
      })
      .catch(() => {
        if (!cancelled) {
          setCatalogError("Не удалось загрузить список предметов.");
        }
      })
      .finally(() => {
        if (!cancelled) setCatalogLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [gradeLevel, publicConfigLoading, publicConfig.subject_catalog_enabled]);

  const rolloutSubjects = React.useMemo(() => {
    if (publicConfig.subjects_all_enabled) {
      return catalogSubjects;
    }
    return catalogSubjects.filter((s) => DEMO_SUBJECT_SLUGS.has(s.slug));
  }, [catalogSubjects, publicConfig.subjects_all_enabled]);

  const filteredSubjects = React.useMemo(
    () => filterCatalogSubjects(rolloutSubjects, subjectSearch),
    [rolloutSubjects, subjectSearch]
  );

  const validatedFamilies = React.useMemo(
    () => new Set(publicConfig.validated_method_families),
    [publicConfig.validated_method_families]
  );

  const selectedSubject = catalogSubjects.find((s) => s.slug === subject);
  const courseOptions = selectedSubject
    ? coursesForGrade(selectedSubject, gradeLevel)
    : [];
  const needsCourse = courseOptions.length > 0;
  const subjectHint = subjectSelectionHint(selectedSubject);

  React.useEffect(() => {
    if (!needsCourse) {
      setCourseSlug("");
      return;
    }
    if (!courseOptions.some((c) => c.slug === courseSlug)) {
      setCourseSlug(courseOptions[0]?.slug ?? "");
    }
  }, [needsCourse, courseOptions, courseSlug]);

  React.useEffect(() => {
    if (
      filteredSubjects.length > 0 &&
      !filteredSubjects.some((s) => s.slug === subject)
    ) {
      setSubject(filteredSubjects[0].slug);
    }
  }, [filteredSubjects, subject]);

  const resetSubjectSearch = React.useCallback(() => {
    setSubjectSearch("");
  }, []);

  const subjectFieldsReady =
    publicConfig.subject_catalog_enabled &&
    !catalogLoading &&
    !publicConfigLoading &&
    catalogSubjects.length > 0 &&
    filteredSubjects.length > 0 &&
    filteredSubjects.some((s) => s.slug === subject) &&
    (!needsCourse || courseSlug.length > 0);

  return {
    publicConfig,
    publicConfigLoading,
    catalogSubjects,
    catalogLoading,
    catalogError,
    rolloutSubjects,
    filteredSubjects,
    subjectSearch,
    setSubjectSearch,
    subject,
    setSubject,
    courseSlug,
    setCourseSlug,
    selectedSubject,
    courseOptions,
    needsCourse,
    subjectHint,
    validatedFamilies,
    subjectFieldsReady,
    resetSubjectSearch,
  };
}
