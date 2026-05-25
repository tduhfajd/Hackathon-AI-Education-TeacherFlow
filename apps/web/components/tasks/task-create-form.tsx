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

interface Props {
  onCancel: () => void;
  onCreated: () => void;
}

type InputMode = "text" | "file";

const GRADES = Array.from({ length: 11 }, (_, i) => i + 1);

const ACCEPTED_FILE_TYPES =
  ".txt,.pdf,.docx,.doc,.png,.jpg,.jpeg,text/plain,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,image/png,image/jpeg";

function subjectAvailableInGrade(entry: CatalogSubject, grade: number): boolean {
  if (entry.grades.includes(grade)) return true;
  return entry.courses.some((c) => c.grades.includes(grade));
}

function coursesForGrade(entry: CatalogSubject, grade: number) {
  return entry.courses.filter((c) => c.grades.includes(grade));
}

function requiredStatusLabel(status: CatalogSubject["required_status"]): string {
  switch (status) {
    case "conditional":
      return " (по выбору школы)";
    case "profile_or_choice":
      return " (профиль)";
    case "required_transition":
      return " (переходный)";
    default:
      return "";
  }
}

export function TaskCreateForm({ onCancel, onCreated }: Props) {
  const router = useRouter();
  const [title, setTitle] = React.useState("");
  const [gradeLevel, setGradeLevel] = React.useState<number>(6);
  const [catalogSubjects, setCatalogSubjects] = React.useState<CatalogSubject[]>(
    []
  );
  const [catalogLoading, setCatalogLoading] = React.useState(true);
  const [subject, setSubject] = React.useState("math");
  const [courseSlug, setCourseSlug] = React.useState("");
  const [originalText, setOriginalText] = React.useState("");
  const [originalHtml, setOriginalHtml] = React.useState("");
  const [inputMode, setInputMode] = React.useState<InputMode>("text");
  const [file, setFile] = React.useState<File | null>(null);
  const [submitting, setSubmitting] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    let cancelled = false;
    setCatalogLoading(true);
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
  }, [gradeLevel]);

  const selectedSubject = catalogSubjects.find((s) => s.slug === subject);
  const courseOptions = selectedSubject
    ? coursesForGrade(selectedSubject, gradeLevel)
    : [];
  const needsCourse = courseOptions.length > 0;

  React.useEffect(() => {
    if (!needsCourse) {
      setCourseSlug("");
      return;
    }
    if (!courseOptions.some((c) => c.slug === courseSlug)) {
      setCourseSlug(courseOptions[0]?.slug ?? "");
    }
  }, [needsCourse, courseOptions, courseSlug]);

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
    !catalogLoading &&
    catalogSubjects.length > 0 &&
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
          onChange={(e) => setGradeLevel(Number(e.target.value))}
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
        <Label htmlFor="subject">Предмет</Label>
        <Select
          id="subject"
          value={subject}
          onChange={(e) => setSubject(e.target.value)}
          disabled={submitting || catalogLoading}
        >
          {catalogSubjects.map((s) => (
            <option key={s.slug} value={s.slug}>
              {s.label}
              {requiredStatusLabel(s.required_status)}
            </option>
          ))}
        </Select>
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
            id="text"
            value={originalHtml}
            onChange={(html, plain) => {
              setOriginalHtml(html);
              setOriginalText(plain);
            }}
            placeholder="Вставьте условие задачи..."
            disabled={submitting}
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
