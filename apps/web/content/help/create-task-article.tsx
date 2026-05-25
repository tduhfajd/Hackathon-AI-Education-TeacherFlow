import Link from "next/link";

import { TaskCreateFormDemo } from "@/components/help/demos/task-create-form-demo";

export function HelpCreateTaskArticle() {
  return (
    <>
      <p>
        Новое задание создаётся на{" "}
        <Link href="/dashboard" className="text-primary hover:underline">
          рабочем столе
        </Link>
        : кнопка «Новое задание» открывает форму ниже.
      </p>

      <TaskCreateFormDemo />

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Сначала класс, потом предмет</h2>
        <p className="mt-2 text-muted-foreground">
          Название — для себя: тема, дата контрольной. Обязательно выбери{" "}
          <strong className="text-foreground">класс (1–11)</strong> — только после
          этого откроется список предметов по программе школы РФ (ФОП 2026). В{" "}
          <strong className="text-foreground">6 классе</strong>, например, доступно{" "}
          <strong className="text-foreground">15 предметов</strong> (биология и
          география есть, физика и химия — с других классов).
        </p>
        <p className="mt-3 text-muted-foreground">
          <strong className="text-foreground">Математика</strong> и{" "}
          <strong className="text-foreground">иностранный язык (английский)</strong>{" "}
          — с полной проверкой сложности (как в демо хакатона). У остальных предметов
          в списке может быть пометка <strong className="text-foreground">«бета»</strong>
          : сервис работает, но пороги и подсказки берутся из общей методики предметной
          семьи, а не из отдельного «золотого» набора.
        </p>
        <p className="mt-3 text-sm text-muted-foreground">
          <strong className="text-foreground">Родной язык</strong>,{" "}
          <strong className="text-foreground">родная литература</strong> и{" "}
          <strong className="text-foreground">второй иностранный</strong> — по выбору
          школы: под полем предмета будет короткая подсказка.
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Текст или файл</h2>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-muted-foreground">
          <li>
            <strong className="text-foreground">Текст</strong> — вставь условие
            в редактор или набери с нуля.
          </li>
          <li>
            <strong className="text-foreground">Файл</strong> — TXT, PDF, DOCX,
            фото (PNG/JPG). С фото система распознаёт текст; проверь результат.
          </li>
        </ul>
        <p className="mt-3 text-sm text-muted-foreground">
          Лимит файла — 10 МБ. Если формат не подходит, появится сообщение об
          ошибке под формой.
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">После создания</h2>
        <p className="mt-2 text-muted-foreground">
          Тебя перенесёт на страницу задания. Там блок «Эталон» — это твоё
          исходное условие. Дальше —{" "}
          <Link href="/help/reference" className="text-primary hover:underline">
            Эталон
          </Link>{" "}
          и{" "}
          <Link href="/help/generate" className="text-primary hover:underline">
            генерация вариантов
          </Link>
          .
        </p>
      </section>
    </>
  );
}
