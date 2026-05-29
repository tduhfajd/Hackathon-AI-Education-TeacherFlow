"use client";

import * as React from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import {
  ApiError,
  methodical as methodicalApi,
  type MaterialScope,
  type MaterialType,
  type MethodicalMaterialUpload,
} from "@/lib/api-client";
import { MATERIAL_TYPE_OPTIONS } from "@/lib/methodical-labels";
import { useSubjectCatalog } from "@/lib/use-subject-catalog";

const ACCEPT = ".txt,.docx,text/plain,application/vnd.openxmlformats-officedocument.wordprocessingml.document";

type Props = {
  onUploaded: (material: MethodicalMaterialUpload) => void;
};

export function MaterialUploadForm({ onUploaded }: Props) {
  const { subjects, loading: catalogLoading } = useSubjectCatalog();
  const [file, setFile] = React.useState<File | null>(null);
  const [title, setTitle] = React.useState("");
  const [materialType, setMaterialType] =
    React.useState<MaterialType>("methodichka");
  const [scope, setScope] = React.useState<MaterialScope>("general");
  const [subject, setSubject] = React.useState("");
  const [grade, setGrade] = React.useState("");
  const [topicTag, setTopicTag] = React.useState("");
  const [busy, setBusy] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const fileInputRef = React.useRef<HTMLInputElement>(null);

  const reset = () => {
    setFile(null);
    setTitle("");
    setMaterialType("methodichka");
    setScope("general");
    setSubject("");
    setGrade("");
    setTopicTag("");
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const onPickFile = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0] ?? null;
    setFile(f);
    if (f && !title.trim()) {
      setTitle(f.name.replace(/\.(txt|docx)$/i, ""));
    }
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!file) {
      setError("Выберите файл DOCX или TXT.");
      return;
    }
    if (!title.trim()) {
      setError("Введите название материала.");
      return;
    }
    if (scope === "subject" && !subject) {
      setError("Для материала по предмету выберите предмет.");
      return;
    }
    setBusy(true);
    try {
      const material = await methodicalApi.upload(file, {
        title: title.trim(),
        material_type: materialType,
        scope,
        subject: scope === "subject" ? subject : undefined,
        grade_level:
          scope === "subject" && grade ? Number(grade) : undefined,
        topic_tag: topicTag.trim() || undefined,
      });
      onUploaded(material);
      reset();
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Не удалось загрузить материал."
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit} className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="space-y-1 sm:col-span-2 lg:col-span-4">
          <Label htmlFor="m_file">Файл (DOCX или TXT, до 2 МБ)</Label>
          <Input
            id="m_file"
            ref={fileInputRef}
            type="file"
            accept={ACCEPT}
            onChange={onPickFile}
          />
        </div>

        <div className="space-y-1 sm:col-span-2 lg:col-span-4">
          <Label htmlFor="m_title">Название</Label>
          <Input
            id="m_title"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Напр.: Критерии оценивания контрольных"
            maxLength={500}
          />
        </div>

        <div className="space-y-1">
          <Label htmlFor="m_type">Тип материала</Label>
          <Select
            id="m_type"
            value={materialType}
            onChange={(e) => setMaterialType(e.target.value as MaterialType)}
          >
            {MATERIAL_TYPE_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ))}
          </Select>
        </div>

        <div className="space-y-1">
          <Label htmlFor="m_scope">Область действия</Label>
          <Select
            id="m_scope"
            value={scope}
            onChange={(e) => setScope(e.target.value as MaterialScope)}
          >
            <option value="general">Общий материал</option>
            <option value="subject">Для предмета/класса</option>
          </Select>
        </div>

        {scope === "subject" ? (
          <>
            <div className="space-y-1">
              <Label htmlFor="m_subject">Предмет</Label>
              <Select
                id="m_subject"
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                disabled={catalogLoading}
              >
                <option value="">Выберите предмет…</option>
                {subjects.map((s) => (
                  <option key={s.slug} value={s.slug}>
                    {s.label}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1">
              <Label htmlFor="m_grade">Класс (необязательно)</Label>
              <Select
                id="m_grade"
                value={grade}
                onChange={(e) => setGrade(e.target.value)}
              >
                <option value="">Любой класс</option>
                {Array.from({ length: 11 }, (_, i) => i + 1).map((g) => (
                  <option key={g} value={g}>
                    {g} класс
                  </option>
                ))}
              </Select>
            </div>
          </>
        ) : null}

        <div className="space-y-1 sm:col-span-2 lg:col-span-4">
          <Label htmlFor="m_tag">Тема / раздел (необязательно)</Label>
          <Input
            id="m_tag"
            value={topicTag}
            onChange={(e) => setTopicTag(e.target.value)}
            placeholder="Напр.: линейные уравнения"
            maxLength={200}
          />
        </div>
      </div>

      {error ? (
        <p
          role="alert"
          className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive"
        >
          {error}
        </p>
      ) : null}

      <Button type="submit" disabled={busy}>
        {busy ? "Загрузка…" : "Загрузить материал"}
      </Button>
    </form>
  );
}
