import type { StatsSummary } from "@/lib/api-client";

/** Russian plural form: 1 задание, 2 задания, 5 заданий. */
export function ruPlural(
  n: number,
  one: string,
  few: string,
  many: string,
): string {
  const mod10 = n % 10;
  const mod100 = n % 100;
  if (mod100 >= 11 && mod100 <= 14) return many;
  if (mod10 === 1) return one;
  if (mod10 >= 2 && mod10 <= 4) return few;
  return many;
}

export function formatCount(n: number): string {
  return n.toLocaleString("ru-RU");
}

export function formatKeepRate(rate: number | null | undefined): {
  hasData: boolean;
  percent: number | null;
  label: string;
} {
  if (rate == null || Number.isNaN(rate)) {
    return { hasData: false, percent: null, label: "—" };
  }
  const percent = Math.round(rate * 100);
  return { hasData: true, percent, label: `${percent}%` };
}

/** One friendly sentence at the top of the stats page. */
export function buildSummaryInsight(data: StatsSummary): string {
  if (data.tasks_count === 0) {
    return "Пока нет учебных заданий — создайте первое на рабочем столе, чтобы здесь появилась сводка.";
  }

  const tasks = `${formatCount(data.tasks_count)} ${ruPlural(
    data.tasks_count,
    "учебное задание",
    "учебных задания",
    "учебных заданий",
  )}`;

  if (data.generations_completed === 0) {
    return `У вас ${tasks}. Запустите генерацию вариантов — тогда появятся остальные показатели.`;
  }

  const gens = `${formatCount(data.generations_completed)} ${ruPlural(
    data.generations_completed,
    "раз",
    "раза",
    "раз",
  )} успешно собирали варианты`;

  if (data.exports_count > 0) {
    const exports = `${formatCount(data.exports_count)} ${ruPlural(
      data.exports_count,
      "раз",
      "раза",
      "раз",
    )} скачивали или готовили файлы для класса`;
    return `У вас ${tasks}, ${gens} и ${exports}.`;
  }

  return `У вас ${tasks} и ${gens}.`;
}

export function qualityHint(percent: number | null): string {
  if (percent == null) {
    return "Показатель появится после первой успешной генерации вариантов.";
  }
  if (percent >= 85) {
    return "Большинство вариантов сразу подходят для урока — остаётся быстро просмотреть карточки.";
  }
  if (percent >= 60) {
    return "Часть вариантов может потребовать ручной проверки или перегенерации — это нормально.";
  }
  return "Часто помогает упростить эталон, уменьшить число вариантов или выбрать режим «Быстрый» для черновика.";
}
