"use client";

import * as React from "react";
import { useRouter } from "next/navigation";

import { ProductIcon } from "@/components/icons/product-icon";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { RichTextEditor } from "@/components/editor";
import { ApiError, tasks, type CatalogSubject } from "@/lib/api-client";
import {
  betaSubjectSuffix,
  groupCatalogSubjects,
  SUBJECT_GROUP_ORDER,
} from "@/lib/subject-catalog-ui";
import { useSubjectCatalogSelection } from "@/lib/use-subject-catalog-selection";

interface Props {
  onCancel: () => void;
  onCreated: () => void;
  /** Help center: live form UI, no create/navigation. */
  demo?: boolean;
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
  validatedFamilies,
}: {
  subjects: CatalogSubject[];
  value: string;
  onChange: (slug: string) => void;
  disabled?: boolean;
  validatedFamilies: ReadonlySet<string>;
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
                {betaSubjectSuffix(s, validatedFamilies)}
              </option>
            ))}
          </optgroup>
        );
      })}
    </Select>
  );
}

export function TaskCreateForm({
  onCancel,
  onCreated,
  demo = false,
}: Props) {
  const router = useRouter();
  const [title, setTitle] = React.useState(
    demo ? "Линейное уравнение, 7 класс" : ""
  );
  const [gradeLevel, setGradeLevel] = React.useState<number>(demo ? 7 : 6);
  const [originalText, setOriginalText] = React.useState(
    demo ? "Решите уравнение 2x + 5 = 13." : ""
  );
  const [originalHtml, setOriginalHtml] = React.useState("");
  const [inputMode, setInputMode] = React.useState<InputMode>("text");
  const [file, setFile] = React.useState<File | null>(null);
  const [submitting, setSubmitting] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const {
    publicConfig,
    publicConfigLoading,
    catalogSubjects,
    catalogLoading,
    catalogError,
    filteredSubjects,
    subjectSearch,
    setSubjectSearch,
    subject,
    setSubject,
    courseSlug,
    setCourseSlug,
    needsCourse,
    subjectHint,
    validatedFamilies,
    subjectFieldsReady,
    resetSubjectSearch,
    courseOptions,
  } = useSubjectCatalogSelection(gradeLevel);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (demo) return;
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

  const displayError = error ?? catalogError;

  const isValid =
    title.trim().length > 0 &&
    subjectFieldsReady &&
    (inputMode === "text" ? originalText.trim().length > 0 : file !== null);

  return (
    <form
      onSubmit={onSubmit}
      className={
        demo
          ? "space-y-4"
          : "space-y-4 rounded-lg border bg-card p-6"
      }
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
            resetSubjectSearch();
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
            validatedFamilies={validatedFamilies}
          />
        )}
        {subjectHint ? (
          <p
            className="rounded-md border border-amber-200/80 bg-amber-50 px-3 py-2 text-sm text-amber-950 dark:border-amber-900/50 dark:bg-amber-950/30 dark:text-amber-100"
            role="status"
          >
            {subjectHint}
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

      {displayError ? (
        <p className="text-sm text-destructive" role="alert">
          {displayError}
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
