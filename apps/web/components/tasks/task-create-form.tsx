"use client";

import * as React from "react";
import { useRouter } from "next/navigation";

import { ProductIcon } from "@/components/icons/product-icon";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { RichTextEditor } from "@/components/editor";
import {
  ApiError,
  subjects as subjectsApi,
  tasks,
  type CatalogSubject,
} from "@/lib/api-client";
import {
  betaSubjectSuffix,
  conditionalSubjectHint,
  coursesForGrade,
  DEMO_SUBJECT_SLUGS,
  filterCatalogSubjects,
  groupCatalogSubjects,
  subjectAvailableInGrade,
  SUBJECT_GROUP_ORDER,
} from "@/lib/subject-catalog-ui";
import { usePublicConfig } from "@/lib/use-public-config";

interface Props {
  onCancel: () => void;
  onCreated: () => void;
}

type InputMode = "text" | "file";

const GRADES = Array.from({ length: 11 }, (_, i) => i + 1);

const ACCEPTED_FILE_TYPES =
  ".txt,.pdf,.docx,.doc,.png,.jpg,.jpeg,text/plain,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,image/png,image/jpeg";

function SubjectGroupedSelect({
  subjects,
  value,
  onChange,
  disabled,
}: {
  subjects: CatalogSubject[];
  value: string;
  onChange: (slug: string) => void;
  disabled?: boolean;
}) {
  const groups = groupCatalogSubjects(subjects);
  const hasAny = SUBJECT_GROUP_ORDER.some(
    (key) => (groups.get(key)?.length ?? 0) > 0
  );

  if (!hasAny) {
    return (
      <p className="text-sm text-muted-foreground">
        Нет предметов по вашему запросу. Сбросьте поиск или выберите другой
        класс.
      </p>
    );
  }

  return (
    <Select
      id="subject"
      value={value}
      onChange={(e) => onChange(e.target.value)}
      disabled={disabled}
    >
      {SUBJECT_GROUP_ORDER.map((key) => {
        const list = groups.get(key) ?? [];
        if (list.length === 0) return null;
        return (
          <optgroup
            key={key}
            label={
              key === "required"
                ? "Обязательные"
                : key === "required_transition"
                  ? "Переходный период"
                  : key === "conditional"
                    ? "По выбору школы"
                    : "Профиль / на выбор"
            }
          >
            {list.map((s) => (
              <option key={s.slug} value={s.slug}>
                {s.label}
                {betaSubjectSuffix(s.slug)}
              </option>
            ))}
          </optgroup>
        );
      })}
    </Select>
  );
}

export function TaskCreateForm({ onCancel, onCreated }: Props) {
  const router = useRouter();
  const { config: publicConfig, loading: publicConfigLoading } = usePublicConfig();
  const [title, setTitle] = React.useState("");
  const [gradeLevel, setGradeLevel] = React.useState<number>(6);
  const [catalogSubjects, setCatalogSubjects] = React.useState<CatalogSubject[]>(
    []
  );
  const [catalogLoading, setCatalogLoading] = React.useState(true);
  const [subjectSearch, setSubjectSearch] = React.useState("");
  const [subject, setSubject] = React.useState("math");
  const [courseSlug, setCourseSlug] = React.useState("");
  const [originalText, setOriginalText] = React.useState("");
  const [originalHtml, setOriginalHtml] = React.useState("");
  const [inputMode, setInputMode] = React.useState<InputMode>("text");
  const [file, setFile] = React.useState<File | null>(null);
  const [submitting, setSubmitting] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    if (publicConfigLoading || !publicConfig.subject_catalog_enabled) {
      return;
    }
    let cancelled = false;
    setCatalogLoading(true);
    setError(null);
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
        if (!cancelled) setError("Не удалось загрузить список предметов.");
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

  const selectedSubject = catalogSubjects.find((s) => s.slug === subject);
  const courseOptions = selectedSubject
    ? coursesForGrade(selectedSubject, gradeLevel)
    : [];
  const needsCourse = courseOptions.length > 0;
  const showConditionalHint =
    selectedSubject?.required_status === "conditional";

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

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const payload = {
        grade_level: gradeLevel,
        ...(needsCourse && courseSlug ? { course_slug: courseSlug } : {}),
      };
      let created;
      if (inputMode === "file" && file) {
        created = await tasks.upload(file, title.trim(), subject, payload);
      } else {
        created = await tasks.create({
          title: title.trim(),
          subject,
          original_text: originalText.trim(),
          ...payload,
          ...(originalHtml.trim()
            ? { original_text_html: originalHtml.trim() }
            : {}),
        });
      }
      onCreated();
      router.push(`/tasks/${created.id}`);
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.status === 415) {
          setError("Неподдерживаемый формат файла. Используйте TXT, PDF, DOCX, PNG или JPG.");
        } else if (err.status === 413) {
          setError("Файл слишком большой. Максимум 10 МБ.");
        } else if (err.status === 422) {
          setError(
            typeof err.message === "string" && err.message.length > 0
              ? err.message
              : "Проверьте поля: название и текст не должны быть пустыми."
          );
        } else {
          setError(err.message);
        }
      } else {
        setError("Не удалось создать задание.");
      }
      setSubmitting(false);
    }
  };

  const isValid =
    title.trim().length > 0 &&
    publicConfig.subject_catalog_enabled &&
    !catalogLoading &&
    !publicConfigLoading &&
    catalogSubjects.length > 0 &&
    filteredSubjects.length > 0 &&
    filteredSubjects.some((s) => s.slug === subject) &&
    (!needsCourse || courseSlug.length > 0) &&
    (inputMode === "text" ? originalText.trim().length > 0 : file !== null);

  return (
    <form
      onSubmit={onSubmit}
      className="space-y-4 rounded-lg border bg-card p-6"
    >
      <div className="space-y-2">
        <Label htmlFor="title">Название</Label>
        <Input
          id="title"
          required
          maxLength={500}
          placeholder="Напр. Уравнение с дробями, 7 класс"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          disabled={submitting}
        />
      </div>

      <div className="space-y-2">
        <Label htmlFor="grade">Класс</Label>
        <Select
          id="grade"
          value={String(gradeLevel)}
          onChange={(e) => {
            setGradeLevel(Number(e.target.value));
            setSubjectSearch("");
          }}
          disabled={submitting || catalogLoading}
        >
          {GRADES.map((g) => (
            <option key={g} value={g}>
              {g} класс
            </option>
          ))}
        </Select>
      </div>

      <div className="space-y-2">
        <Label htmlFor="subject_search">Предмет</Label>
        <Input
          id="subject_search"
          type="search"
          placeholder="Поиск по названию…"
          value={subjectSearch}
          onChange={(e) => setSubjectSearch(e.target.value)}
          disabled={submitting || catalogLoading}
          aria-describedby="subject-hint"
        />
        {!publicConfig.subject_catalog_enabled ? (
          <p id="subject-hint" className="text-sm text-destructive" role="alert">
            Список предметов временно недоступен. Попробуйте позже.
          </p>
        ) : catalogLoading || publicConfigLoading ? (
          <p id="subject-hint" className="text-sm text-muted-foreground">
            Загрузка предметов для {gradeLevel} класса…
          </p>
        ) : catalogSubjects.length === 0 ? (
          <p id="subject-hint" className="text-sm text-destructive" role="alert">
            Для этого класса нет доступных предметов в каталоге.
          </p>
        ) : (
          <SubjectGroupedSelect
            subjects={filteredSubjects}
            value={subject}
            onChange={setSubject}
            disabled={submitting || catalogLoading}
          />
        )}
        {showConditionalHint ? (
          <p
            className="rounded-md border border-amber-200/80 bg-amber-50 px-3 py-2 text-sm text-amber-950 dark:border-amber-900/50 dark:bg-amber-950/30 dark:text-amber-100"
            role="status"
          >
            {conditionalSubjectHint()}
          </p>
        ) : null}
      </div>

      {needsCourse ? (
        <div className="space-y-2">
          <Label htmlFor="course">Курс</Label>
          <Select
            id="course"
            value={courseSlug}
            onChange={(e) => setCourseSlug(e.target.value)}
            disabled={submitting || catalogLoading}
          >
            {courseOptions.map((c) => (
              <option key={c.slug} value={c.slug}>
                {c.label}
              </option>
            ))}
          </Select>
        </div>
      ) : null}

      <div className="space-y-2">
        <Label>Способ ввода</Label>
        <div className="flex gap-2">
          <Button
            type="button"
            variant={inputMode === "text" ? "default" : "outline"}
            size="sm"
            className="gap-2"
            onClick={() => setInputMode("text")}
            disabled={submitting}
          >
            <ProductIcon name="file-text" size="sm" />
            Текст
          </Button>
          <Button
            type="button"
            variant={inputMode === "file" ? "default" : "outline"}
            size="sm"
            className="gap-2"
            onClick={() => setInputMode("file")}
            disabled={submitting}
          >
            <ProductIcon name="upload" size="sm" />
            Файл / Фото
          </Button>
        </div>
      </div>

      {inputMode === "text" ? (
        <div className="space-y-2">
          <Label htmlFor="text">Текст задания</Label>
          <RichTextEditor
            value={originalText}
            valueHtml={originalHtml}
            onChangeHtml={setOriginalHtml}
            onChangeText={setOriginalText}
            placeholder="Вставьте условие задачи..."
            editable={!submitting}
            minHeight="200px"
            showToolbar
          />
        </div>
      ) : (
        <div className="space-y-2">
          <Label htmlFor="file">Файл</Label>
          <Input
            id="file"
            type="file"
            accept={ACCEPTED_FILE_TYPES}
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            disabled={submitting}
          />
        </div>
      )}

      {error ? (
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      ) : null}

      <div className="flex gap-2 pt-2">
        <Button type="submit" disabled={!isValid || submitting}>
          {submitting ? "Создаём…" : "Создать задание"}
        </Button>
        <Button
          type="button"
          variant="outline"
          onClick={onCancel}
          disabled={submitting}
        >
          Отмена
        </Button>
      </div>
    </form>
  );
}
