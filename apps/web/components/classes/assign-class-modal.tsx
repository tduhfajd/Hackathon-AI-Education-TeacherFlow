"use client";

import * as React from "react";
import Link from "next/link";

import { ProductIcon } from "@/components/icons/product-icon";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import {
  ApiError,
  assignments as assignmentsApi,
  classes as classesApi,
  share as shareApi,
  type AssignmentRow,
  type ClassMember,
  type ClassSummary,
  type VariantSetAssignment,
} from "@/lib/api-client";
import { downloadExportFile } from "@/lib/export-download";

type MemberFlags = {
  member_id: number;
  display_name: string;
  on_site: boolean;
  remote: boolean;
};

type AssignClassModalProps = {
  variantSetId: number;
  open: boolean;
  onOpenChange: (open: boolean) => void;
};

export function AssignClassModal({
  variantSetId,
  open,
  onOpenChange,
}: AssignClassModalProps) {
  const dialogRef = React.useRef<HTMLDialogElement>(null);
  const [step, setStep] = React.useState<"class" | "members" | "result">("class");
  const [classList, setClassList] = React.useState<ClassSummary[]>([]);
  const [selectedClassId, setSelectedClassId] = React.useState<number | "">("");
  const [memberFlags, setMemberFlags] = React.useState<MemberFlags[]>([]);
  const [assignment, setAssignment] = React.useState<VariantSetAssignment | null>(
    null
  );
  const [error, setError] = React.useState<string | null>(null);
  const [busy, setBusy] = React.useState(false);

  React.useEffect(() => {
    const el = dialogRef.current;
    if (!el) return;
    if (open && !el.open) el.showModal();
    if (!open && el.open) el.close();
  }, [open]);

  const reset = React.useCallback(() => {
    setStep("class");
    setSelectedClassId("");
    setMemberFlags([]);
    setAssignment(null);
    setError(null);
  }, []);

  const loadClasses = React.useCallback(async () => {
    setError(null);
    try {
      const list = await classesApi.list();
      setClassList(list);
      if (list.length === 1) setSelectedClassId(list[0].id);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Не удалось загрузить классы."
      );
    }
  }, []);

  React.useEffect(() => {
    if (!open) return;
    reset();
    void loadClasses();
    void assignmentsApi.latest(variantSetId).then((latest) => {
      if (latest) setAssignment(latest);
    });
  }, [open, variantSetId, loadClasses, reset]);

  const loadMembers = async (classId: number) => {
    setBusy(true);
    setError(null);
    try {
      const members = await classesApi.listMembers(classId);
      setMemberFlags(
        members.map((m: ClassMember) => ({
          member_id: m.id,
          display_name: m.display_name,
          on_site: true,
          remote: false,
        }))
      );
      setStep("members");
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Не удалось загрузить состав."
      );
    } finally {
      setBusy(false);
    }
  };

  const runAssign = async () => {
    if (selectedClassId === "") return;
    setBusy(true);
    setError(null);
    try {
      const result = await assignmentsApi.create(variantSetId, {
        class_id: selectedClassId,
        members: memberFlags.map((m) => ({
          member_id: m.member_id,
          on_site: m.on_site,
          remote: m.remote,
        })),
      });
      setAssignment(result);
      setStep("result");
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Не удалось назначить варианты."
      );
    } finally {
      setBusy(false);
    }
  };

  const runShuffle = async () => {
    if (!assignment) return;
    setBusy(true);
    setError(null);
    try {
      const result = await assignmentsApi.shuffle(variantSetId, assignment.id);
      setAssignment(result);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Не удалось перемешать заново."
      );
    } finally {
      setBusy(false);
    }
  };

  const toggleFlag = (
    memberId: number,
    key: "on_site" | "remote",
    value: boolean
  ) => {
    setMemberFlags((prev) =>
      prev.map((m) =>
        m.member_id === memberId ? { ...m, [key]: value } : m
      )
    );
  };

  const activeCount = memberFlags.filter((m) => m.on_site || m.remote).length;
  const onSiteCount = memberFlags.filter((m) => m.on_site).length;

  return (
    <dialog
      ref={dialogRef}
      className="w-[min(100%,42rem)] max-h-[90vh] overflow-y-auto rounded-lg border border-border bg-card p-0 shadow-xl backdrop:bg-black/40 open:flex open:flex-col"
      onClose={() => onOpenChange(false)}
    >
      <div className="flex items-center justify-between border-b border-border px-5 py-4">
        <h2 className="text-lg font-semibold">Раздать классу</h2>
        <Button
          type="button"
          variant="ghost"
          size="sm"
          onClick={() => onOpenChange(false)}
        >
          Закрыть
        </Button>
      </div>

      <div className="space-y-4 px-5 py-4">
        {error ? (
          <p className="text-sm text-destructive" role="alert">
            {error}
          </p>
        ) : null}

        {step === "class" ? (
          <>
            <p className="text-sm text-muted-foreground">
              Выберите класс. Состав учеников настраивается на странице{" "}
              <Link href="/classes" className="underline">
                Классы
              </Link>
              .
            </p>
            {classList.length === 0 ? (
              <p className="text-sm text-muted-foreground">
                Нет классов.{" "}
                <Link href="/classes" className="font-medium underline">
                  Создайте класс
                </Link>{" "}
                и добавьте учеников.
              </p>
            ) : (
              <div className="space-y-2">
                <Label htmlFor="assign-class">Класс</Label>
                <Select
                  id="assign-class"
                  value={selectedClassId === "" ? "" : String(selectedClassId)}
                  onChange={(e) =>
                    setSelectedClassId(
                      e.target.value ? Number(e.target.value) : ""
                    )
                  }
                >
                  <option value="">— выберите —</option>
                  {classList.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name} ({c.member_count})
                    </option>
                  ))}
                </Select>
              </div>
            )}
            <div className="flex justify-end gap-2 pt-2">
              <Button
                disabled={
                  busy || selectedClassId === "" || classList.length === 0
                }
                onClick={() => void loadMembers(Number(selectedClassId))}
              >
                Далее
              </Button>
            </div>
          </>
        ) : null}

        {step === "members" ? (
          <>
            <p className="text-sm text-muted-foreground">
              Отметьте, кто на уроке (печать) и кто на дистанции (ссылка). Если
              оба сняты — ученик не участвует в раздаче.
            </p>
            <ul className="max-h-64 divide-y divide-border overflow-y-auto rounded-md border border-border">
              {memberFlags.map((m) => (
                <li
                  key={m.member_id}
                  className="flex flex-wrap items-center justify-between gap-3 px-3 py-2 text-sm"
                >
                  <span className="font-medium">{m.display_name}</span>
                  <div className="flex gap-4">
                    <label className="flex items-center gap-1.5">
                      <input
                        type="checkbox"
                        className="size-4 accent-primary"
                        checked={m.on_site}
                        onChange={(e) =>
                          toggleFlag(m.member_id, "on_site", e.target.checked)
                        }
                      />
                      На уроке
                    </label>
                    <label className="flex items-center gap-1.5">
                      <input
                        type="checkbox"
                        className="size-4 accent-primary"
                        checked={m.remote}
                        onChange={(e) =>
                          toggleFlag(m.member_id, "remote", e.target.checked)
                        }
                      />
                      Дистанция
                    </label>
                  </div>
                </li>
              ))}
            </ul>
            <p className="text-xs text-muted-foreground">
              Участвуют: {activeCount} · на уроке: {onSiteCount}
            </p>
            <div className="flex flex-wrap justify-between gap-2 pt-2">
              <Button variant="outline" onClick={() => setStep("class")}>
                Назад
              </Button>
              <Button
                disabled={busy || activeCount === 0}
                onClick={() => void runAssign()}
              >
                Назначить
              </Button>
            </div>
          </>
        ) : null}

        {step === "result" && assignment ? (
          <AssignmentResultTable
            variantSetId={variantSetId}
            assignment={assignment}
            busy={busy}
            onShuffle={() => void runShuffle()}
            onBack={() => setStep("members")}
          />
        ) : null}
      </div>
    </dialog>
  );
}

function AssignmentResultTable({
  variantSetId,
  assignment,
  busy,
  onShuffle,
  onBack,
}: {
  variantSetId: number;
  assignment: VariantSetAssignment;
  busy: boolean;
  onShuffle: () => void;
  onBack: () => void;
}) {
  const { warnings, rows, class_name: className, id: assignmentId } = assignment;
  const onSiteCount = rows.filter((r) => r.on_site).length;
  const [showVariantNumber, setShowVariantNumber] = React.useState(true);

  const downloadPdf = (mode: "handouts" | "answer_key") => {
    const path = assignmentsApi.exportPdf(variantSetId, assignmentId, mode, {
      show_variant_number:
        mode === "handouts" ? showVariantNumber : true,
    });
    const suffix = mode === "handouts" ? "handouts" : "answer_key";
    void downloadExportFile(path, `assignment_${assignmentId}_${suffix}.pdf`, {
      method: "POST",
    });
  };

  return (
    <>
      <p className="text-sm text-muted-foreground">
        Класс «{className}» — назначение сохранено. Для дистанта нажмите
        «Поделиться» — ссылка без ответа, с именем ученика на странице.
      </p>
      <AssignmentWarningsBanner warnings={warnings} />
      <div className="overflow-x-auto rounded-md border border-border">
        <table className="w-full text-left text-sm">
          <thead className="bg-muted/40 text-xs uppercase text-muted-foreground">
            <tr>
              <th className="px-3 py-2">Ученик</th>
              <th className="px-3 py-2">Вариант</th>
              <th className="px-3 py-2">На уроке</th>
              <th className="px-3 py-2">Дистанция</th>
              <th className="px-3 py-2">Ссылка</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {rows.map((row: AssignmentRow) => (
              <tr key={row.id}>
                <td className="px-3 py-2">{row.display_name}</td>
                <td className="px-3 py-2">№ {row.variant_index}</td>
                <td className="px-3 py-2">{row.on_site ? "да" : "—"}</td>
                <td className="px-3 py-2">{row.remote ? "да" : "—"}</td>
                <td className="px-3 py-2">
                  {row.remote ? <ShareAssignmentRowButton rowId={row.id} /> : "—"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <label className="flex cursor-pointer items-start gap-2 rounded-md border border-border bg-muted/30 px-3 py-2.5 text-sm leading-snug">
        <input
          type="checkbox"
          className="mt-0.5 size-4 accent-primary"
          checked={showVariantNumber}
          onChange={(e) => setShowVariantNumber(e.target.checked)}
        />
        <span>
          Печатать номер варианта на листе ученика
          <span className="mt-0.5 block text-xs text-muted-foreground">
            Влияет на PDF «на уроке». По умолчанию включено — снимите, чтобы
            усложнить сравнение заданий между учениками
          </span>
        </span>
      </label>
      <div className="flex flex-wrap gap-2 pt-2">
        <Button
          variant="outline"
          disabled={onSiteCount === 0}
          onClick={() => downloadPdf("handouts")}
        >
          <ProductIcon name="download" size="sm" />
          Скачать PDF (на уроке)
        </Button>
        <Button variant="outline" onClick={() => downloadPdf("answer_key")}>
          <ProductIcon name="download" size="sm" />
          Скачать ключ
        </Button>
      </div>
      <div className="flex flex-wrap justify-between gap-2">
        <Button variant="outline" onClick={onBack}>
          Изменить состав
        </Button>
        <Button variant="outline" disabled={busy} onClick={onShuffle}>
          <ProductIcon name="replace" size="sm" />
          Перемешать заново
        </Button>
      </div>
    </>
  );
}

function AssignmentWarningsBanner({
  warnings,
}: {
  warnings: VariantSetAssignment["warnings"];
}) {
  const { active_count: activeCount, variant_count: variantCount } = warnings;
  const perVariant =
    variantCount > 0 ? Math.floor(activeCount / variantCount) : 0;
  const remainder = variantCount > 0 ? activeCount % variantCount : 0;

  return (
    <div className="space-y-2">
      <p className="text-sm text-muted-foreground">
        Участвуют {activeCount} учеников · сгенерировано {variantCount} вариантов
        {variantCount > 0 && activeCount > variantCount
          ? ` (≈${perVariant} на вариант${remainder ? `, ${remainder} вариант(ов) на ${perVariant + 1}` : ""})`
          : ""}
        .
      </p>
      {warnings.variants_repeat ? (
        <p className="rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-950 dark:bg-amber-950/40 dark:text-amber-100">
          Варианты повторяются: учеников ({activeCount}) больше, чем уникальных
          заданий ({variantCount}). Распределение остаётся равномерным.
        </p>
      ) : null}
      {warnings.unused_variants ? (
        <p className="rounded-md bg-muted/50 px-3 py-2 text-sm text-muted-foreground">
          Не все варианты использованы: {variantCount - activeCount} из{" "}
          {variantCount} заданий не назначены ни одному ученику.
        </p>
      ) : null}
    </div>
  );
}

function ShareAssignmentRowButton({ rowId }: { rowId: number }) {
  const [busy, setBusy] = React.useState(false);
  const [copied, setCopied] = React.useState(false);

  const handleShare = async () => {
    setBusy(true);
    try {
      const link = await shareApi.createForAssignmentRow(rowId);
      await navigator.clipboard.writeText(link.url);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2500);
    } catch {
      setCopied(false);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex flex-col items-start gap-1">
      <Button
        type="button"
        variant="outline"
        size="sm"
        className="gap-1.5"
        disabled={busy}
        onClick={() => void handleShare()}
      >
        <ProductIcon name="share-2" size="sm" />
        {busy ? "…" : "Поделиться"}
      </Button>
      {copied ? (
        <span className="text-xs text-emerald-700 dark:text-emerald-400">
          Ссылка скопирована · без ответа
        </span>
      ) : null}
    </div>
  );
}

export function AssignToClassButton({
  variantSetId,
}: {
  variantSetId: number;
}) {
  const [open, setOpen] = React.useState(false);

  return (
    <>
      <Button
        variant="outline"
        size="sm"
        className="gap-2"
        onClick={() => setOpen(true)}
      >
        <ProductIcon name="users" size="sm" />
        Раздать классу
      </Button>
      <AssignClassModal
        variantSetId={variantSetId}
        open={open}
        onOpenChange={setOpen}
      />
    </>
  );
}
