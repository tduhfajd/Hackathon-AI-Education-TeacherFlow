import Link from "next/link";

import { StatsSummaryDemo } from "@/components/help/demos/stats-summary-demo";

export function HelpStatsArticle() {
  return (
    <>
      <p>
        <strong>Статистика</strong> — простая сводка вашей работы в TeacherFlow:
        сколько заданий создано, сколько раз вы собрали варианты и скачали
        материалы для класса.
      </p>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Это не оценки учеников</h2>
        <p className="mt-2 text-muted-foreground">
          Здесь нет баллов класса и успеваемости — только то, что вы сделали в
          сервисе. Удобно вспомнить, сколько контрольных уже подготовили за
          четверть, или оценить, насколько варианты обычно получаются «с первого
          раза».
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Что означают блоки</h2>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-muted-foreground">
          <li>
            <strong className="text-foreground">Ваши материалы</strong> —
            учебные задания (эталоны) и наборы вариантов после «Сгенерировать».
          </li>
          <li>
            <strong className="text-foreground">Генерация и раздача</strong> —
            успешные генерации и скачивания PDF, Word или архива.
          </li>
          <li>
            <strong className="text-foreground">Качество</strong> — доля
            вариантов с меткой «можно принять» без перегенерации (по последним 50
            генерациям).
          </li>
        </ul>
        <StatsSummaryDemo />
        <p className="mt-3 text-sm text-muted-foreground">
          Если страница пустая — создайте первое задание на{" "}
          <Link href="/dashboard" className="text-primary hover:underline">
            рабочем столе
          </Link>
          .
        </p>
      </section>
    </>
  );
}
