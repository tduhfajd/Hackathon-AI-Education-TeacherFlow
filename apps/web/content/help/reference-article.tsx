import Link from "next/link";

import { ReferenceAnalysisDemo } from "@/components/help/demos/reference-analysis-demo";

export function HelpReferenceArticle() {
  return (
    <>
      <p>
        <strong>Эталон</strong> — это твоё исходное задание. Варианты строятся
        от него: система старается сохранить сложность и структуру, меняя числа,
        контекст или формулировки.
      </p>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Редактирование</h2>
        <p className="mt-2 text-muted-foreground">
          Нажми на текст эталона — откроется редактор. Правки сохраняются
          автоматически; когда закончишь, нажми «Готово». Если эталон
          сильно изменился, имеет смысл снова нажать «Проанализировать» перед
          новой генерацией.
        </p>
      </section>

      <ReferenceAnalysisDemo />

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Что показывает анализ</h2>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-muted-foreground">
          <li>Тип задания и уровень сложности — «на глаз» системы.</li>
          <li>Что можно менять в вариантах (числа, сюжет, формулировки).</li>
          <li>Что лучше не трогать — ключевые элементы условия.</li>
        </ul>
        <p className="mt-3 text-sm text-muted-foreground">
          Это подсказка, не оценка в баллах. Решение всё равно за тобой.
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Дальше</h2>
        <p className="mt-2 text-muted-foreground">
          Когда эталон готов — переходи к{" "}
          <Link href="/help/generate" className="text-primary hover:underline">
            генерации вариантов
          </Link>
          .
        </p>
      </section>
    </>
  );
}
