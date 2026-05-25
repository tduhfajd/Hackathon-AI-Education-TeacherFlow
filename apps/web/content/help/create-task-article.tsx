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
        <h2 className="text-xl font-semibold">Название и предмет</h2>
        <p className="mt-2 text-muted-foreground">
          Название — для себя: класс, тема, дата контрольной. Сначала выбери{" "}
          <strong className="text-foreground">класс (1–11)</strong> — список
          предметов подстроится под программу. Для{" "}
          <strong className="text-foreground">математики</strong> и{" "}
          <strong className="text-foreground">английского</strong> действует полный
          контроль сложности; у остальных предметов в подписи «бета» — качество
          вариантов может отличаться.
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
