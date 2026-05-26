import Link from "next/link";

import { LibraryTaskRowDemo } from "@/components/help/demos/library-task-row-demo";
import { LibraryToolbarDemo } from "@/components/help/demos/library-toolbar-demo";

export function HelpLibraryArticle() {
  return (
    <>
      <p>
        <strong>Библиотека</strong> — все твои задания в одном месте. Удобно
        вернуться к прошлой контрольной или найти работу по названию.
      </p>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Поиск и сортировка</h2>
        <p className="mt-2 text-muted-foreground">
          Строка поиска фильтрует по названию. Список показывает предмет и тег
          темы — кнопка «Открыть» ведёт на страницу задания.
        </p>
        <LibraryToolbarDemo />
        <LibraryTaskRowDemo />
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Закрепить</h2>
        <p className="mt-2 text-muted-foreground">
          Закреплённые задания остаются наверху списка — например, то, с чем
          работаешь на этой неделе. Иконка булавки на карточке задания.
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Удаление</h2>
        <p className="mt-2 text-muted-foreground">
          Удалить задание можно на его странице. Это необратимо: эталон и все
          комплекты вариантов пропадут.
        </p>
      </section>

      <p className="mt-8 text-sm text-muted-foreground">
        Новое задание быстрее создать с{" "}
        <Link href="/dashboard" className="text-primary hover:underline">
          рабочего стола
        </Link>
        ; библиотека — для возврата к уже созданному.
      </p>
    </>
  );
}
