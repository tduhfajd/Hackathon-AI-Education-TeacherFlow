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
  type MethodicalMaterial,
} from "@/lib/api-client";
import { MATERIAL_TYPE_OPTIONS } from "@/lib/methodical-labels";
import { useSubjectCatalog } from "@/lib/use-subject-catalog";

type Props = {
  material: MethodicalMaterial;
  onSaved: (updated: MethodicalMaterial) => void;
  onClose: () => void;
};

export function MaterialEditModal({ material, onSaved, onClose }: Props) {
  const { subjects, loading: catalogLoading } = useSubjectCatalog();
  const [title, setTitle] = React.useState(material.title);
  const [materialType, setMaterialType] = React.useState<MaterialType>(
    material.material_type
  );
  const [scope, setScope] = React.useState<MaterialScope>(material.scope);
  const [subject, setSubject] = React.useState(material.subject ?? "");
  const [grade, setGrade] = React.useState(
    material.grade_level ? String(material.grade_level) : ""
  );
  const [topicTag, setTopicTag] = React.useState(material.topic_tag ?? "");
  const [busy, setBusy] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!title.trim()) {
      setError("Введите название.");
      return;
    }
    if (scope === "subject" && !subject) {
      setError("Для материала по предмету выберите предмет.");
      return;
    }
    setBusy(true);
    try {
      const updated = await methodicalApi.update(material.id, {
        title: title.trim(),
        material_type: materialType,
        scope,
        subject: scope === "subject" ? subject : undefined,
        grade_level: scope === "subject" && grade ? Number(grade) : undefined,
        topic_tag: topicTag.trim() || undefined,
      });
      onSaved(updated);
      onClose();
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Не удалось сохранить изменения."
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
      role="dialog"
      aria-modal="true"
    >
      <div className="w-full max-w-lg rounded-xl border bg-card p-6 shadow-xl">
        <h2 className="text-base font-semibold">Редактировать материал</h2>
        <form onSubmit={submit} className="mt-4 space-y-4">
          <div className="space-y-1">
            <Label htmlFor="e_title">Название</Label>
            <Input
              id="e_title"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              maxLength={500}
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1">
              <Label htmlFor="e_type">Тип</Label>
              <Select
                id="e_type"
                value={materialType}
                onChange={(e) =>
                  setMaterialType(e.target.value as MaterialType)
                }
              >
                {MATERIAL_TYPE_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1">
              <Label htmlFor="e_scope">Область</Label>
              <Select
                id="e_scope"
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
                  <Label htmlFor="e_subject">Предмет</Label>
                  <Select
                    id="e_subject"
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
                  <Label htmlFor="e_grade">Класс</Label>
                  <Select
                    id="e_grade"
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

            <div className="space-y-1 sm:col-span-2">
              <Label htmlFor="e_tag">Тема / раздел</Label>
              <Input
                id="e_tag"
                value={topicTag}
                onChange={(e) => setTopicTag(e.target.value)}
                maxLength={200}
              />
            </div>
          </div>

          {error ? (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          ) : null}

          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" size="sm" onClick={onClose}>
              Отмена
            </Button>
            <Button type="submit" size="sm" disabled={busy}>
              {busy ? "Сохранение…" : "Сохранить"}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
