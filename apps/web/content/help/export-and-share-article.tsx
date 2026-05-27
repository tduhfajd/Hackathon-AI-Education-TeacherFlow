import Link from "next/link";

import { AssignClassButtonDemo } from "@/components/help/demos/assign-class-button-demo";
import { ExportDownloadMenuDemo } from "@/components/help/demos/export-download-menu-demo";

export function HelpExportAndShareArticle() {
  return (
    <>
      <p>
        Когда комплект готов (статус «Готово» или «Частично»), можно скачать
        файлы, показать на экране или раздать классу.
      </p>

      <ExportDownloadMenuDemo />

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Что внутри «Скачать»</h2>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-muted-foreground">
          <li>
            <strong className="text-foreground">PDF</strong> — для печати или
            отправки; можно с ответами или без.
          </li>
          <li>
            <strong className="text-foreground">DOCX</strong> — правка в Word.
          </li>
          <li>
            <strong className="text-foreground">ZIP</strong> — отдельный файл
            на каждый вариант.
          </li>
        </ul>
        <p className="mt-3 text-sm text-muted-foreground">
          Пока идут проверки, кнопка может быть неактивна — дождись окончания
          генерации.
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Ссылка на один вариант</h2>
        <p className="mt-2 text-muted-foreground">
          На карточке варианта — «Поделиться». Ссылка открывается без входа;
          <strong className="text-foreground"> ответа ученик не видит</strong>.
          Удобно для домашки или чата с классом. В URL есть уникальный `slug` —
          это идентификатор раздачи (session ID этой публичной ссылки).
        </p>
      </section>

      <AssignClassButtonDemo />

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Раздача по списку класса</h2>
        <p className="mt-2 text-muted-foreground">
          Сначала создай класс и добавь учеников —{" "}
          <Link href="/help/classes" className="text-primary hover:underline">
            Классы
          </Link>
          . Затем «Раздать классу»: система назначит варианты (по одному на
          ученика или как ты выберешь в окне).
        </p>
      </section>
    </>
  );
}
