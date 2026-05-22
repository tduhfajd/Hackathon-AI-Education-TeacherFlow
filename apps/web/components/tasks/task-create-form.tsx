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
  tasks,
  type Subject,
} from "@/lib/api-client";

interface Props {
  onCancel: () => void;
  onCreated: () => void;
}

type InputMode = "text" | "file";

const ACCEPTED_FILE_TYPES =
  ".txt,.pdf,.docx,.doc,.png,.jpg,.jpeg,text/plain,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,image/png,image/jpeg";

export function TaskCreateForm({ onCancel, onCreated }: Props) {
  const router = useRouter();
  const [title, setTitle] = React.useState("");
  const [subject, setSubject] = React.useState<Subject>("math");
  const [originalText, setOriginalText] = React.useState("");
  const [originalHtml, setOriginalHtml] = React.useState("");
  const [inputMode, setInputMode] = React.useState<InputMode>("text");
  const [file, setFile] = React.useState<File | null>(null);
  const [submitting, setSubmitting] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      let created;
      if (inputMode === "file" && file) {
        created = await tasks.upload(file, title.trim(), subject);
      } else {
        created = await tasks.create({
          title: title.trim(),
          subject,
          original_text: originalText.trim(),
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
          setError("Проверьте поля: название и текст не должны быть пустыми.");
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
        <Label htmlFor="subject">Предмет</Label>
        <Select
          id="subject"
          value={subject}
          onChange={(e) => setSubject(e.target.value as Subject)}
          disabled={submitting}
        >
          <option value="math">Математика</option>
          <option value="english">Английский</option>
        </Select>
      </div>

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
          <Label>Эталонное задание</Label>
          <RichTextEditor
            placeholder="Вставьте текст задания, которое нужно размножить в N вариантов."
            onChangeText={setOriginalText}
            onChangeHtml={setOriginalHtml}
            minHeight="140px"
            showToolbar
          />
          <p className="text-xs text-muted-foreground">
            Поддерживается форматирование: жирный, списки, цитаты.
          </p>
        </div>
      ) : (
        <div className="space-y-2">
          <Label htmlFor="file_upload">Файл задания</Label>
          <Input
            id="file_upload"
            type="file"
            accept={ACCEPTED_FILE_TYPES}
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            disabled={submitting}
          />
          <p className="text-xs text-muted-foreground">
            TXT, PDF, DOCX, PNG или JPG. Макс. 10 МБ. Изображения
            обрабатываются через OCR.
          </p>
        </div>
      )}

      {error && (
        <p
          role="alert"
          className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive"
        >
          {error}
        </p>
      )}

      <div className="flex justify-end gap-2">
        <Button
          type="button"
          variant="outline"
          onClick={onCancel}
          disabled={submitting}
        >
          Отмена
        </Button>
        <Button type="submit" disabled={submitting || !isValid}>
          {submitting ? "Создаём…" : "Создать"}
        </Button>
      </div>
    </form>
  );
}
