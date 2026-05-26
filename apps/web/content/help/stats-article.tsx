import Link from "next/link";

import { StatsSummaryDemo } from "@/components/help/demos/stats-summary-demo";

export function HelpStatsArticle() {
  return (
    <>
      <p>
        <strong>Статистика</strong> — сводка по твоей работе в сервисе: сколько
        заданий создано, сколько генераций запущено, как недавно пользовался
        системой.
      </p>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Зачем смотреть</h2>
        <p className="mt-2 text-muted-foreground">
          Это не оценки учеников — только твоя активность. Удобно вспомнить,
          сколько комплектов уже собрано за четверть, или проверить, что
          генерации проходят регулярно.
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Цифры на экране</h2>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-muted-foreground">
          <li>Количество заданий и успешных генераций.</li>
          <li>Экспорты, средний keep-rate и суммарные вызовы LLM.</li>
        </ul>
        <StatsSummaryDemo />
        <p className="mt-3 text-sm text-muted-foreground">
          Если раздел пустой — ты ещё не создавал заданий или не завершал
          генерацию. Начни с{" "}
          <Link href="/help/start" className="text-primary hover:underline">
            С чего начать
          </Link>
          .
        </p>
      </section>
    </>
  );
}
