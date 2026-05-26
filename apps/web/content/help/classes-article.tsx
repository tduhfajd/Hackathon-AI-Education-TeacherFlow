import Link from "next/link";

import { ClassCreateFormDemo } from "@/components/help/demos/class-create-form-demo";
import { ClassMemberImportDemo } from "@/components/help/demos/class-member-import-demo";

export function HelpClassesArticle() {
  return (
    <>
      <p>
        Раздел <strong>Классы</strong> — списки учеников. Они нужны, чтобы
        раздавать разные варианты одного задания без ручной рассылки.
      </p>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Создать класс</h2>
        <p className="mt-2 text-muted-foreground">
          На странице «Классы» — форма «Новый класс», введи название (например,
          «7Б 2025»). Откроется карточка класса.
        </p>
        <ClassCreateFormDemo />
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Добавить учеников</h2>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-muted-foreground">
          <li>
            <strong className="text-foreground">Вставить список</strong> — по
            одному имени в строке или через запятую. Сначала «Предпросмотр»,
            потом «Добавить в класс».
          </li>
          <li>
            <strong className="text-foreground">Импорт из Word</strong> — файл
            .docx, по одному имени в абзаце.
          </li>
        </ul>
        <ClassMemberImportDemo />
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Раздача с задания</h2>
        <p className="mt-2 text-muted-foreground">
          На странице задания, когда варианты готовы, нажми «Раздать классу».
          Выбери класс и подтверди. Подробнее —{" "}
          <Link
            href="/help/export-and-share"
            className="text-primary hover:underline"
          >
            Экспорт и раздача
          </Link>
          .
        </p>
      </section>
    </>
  );
}
