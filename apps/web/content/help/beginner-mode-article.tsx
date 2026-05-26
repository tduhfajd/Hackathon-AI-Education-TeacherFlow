import Link from "next/link";

import { BeginnerModeDemo } from "@/components/help/demos/beginner-mode-demo";

export function HelpBeginnerModeArticle() {
  return (
    <>
      <p>
        <strong>Режим новичка</strong> — галочка в шапке рабочего стола, на
        странице задания и в библиотеке. Когда он включён, наведи курсор (или
        фокус с клавиатуры) на обведённые элементы — появится короткая подсказка,
        что это за кнопка или блок.
      </p>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Что подсвечивается</h2>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-muted-foreground">
          <li>
            Анализ эталона, режим «Быстрый / Полный», стратегии и пресеты
            вариации, закреплённые фрагменты, кнопка «Сгенерировать».
          </li>
          <li>
            Карточки вариантов: вердикт, бейджи судей, «Уточнить»,
            «Перегенерировать», «Удалить», экспорт.
          </li>
          <li>
            Сводка по комплекту, сравнение с эталоном, раздача классу, скачивание
            PDF/DOCX.
          </li>
        </ul>
        <p className="mt-3 text-sm text-muted-foreground">
          Обычные действия вроде «Назад», «Выйти» или названия разделов в меню{" "}
          <strong className="text-foreground">без</strong> подсказок — они
          очевидны.
        </p>
        <BeginnerModeDemo />
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Как включить</h2>
        <ol className="mt-3 list-decimal space-y-2 pl-5 text-muted-foreground">
          <li>
            Найди галочку <strong className="text-foreground">«Режим новичка»</strong>{" "}
            справа в шапке (рядом с «Справка»).
          </li>
          <li>
            Включи — настройка сохранится в браузере на этом устройстве.
          </li>
          <li>
            Выключи, когда привыкнешь к интерфейсу; подсказки исчезнут.
          </li>
        </ol>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Справка и подсказки</h2>
        <p className="mt-2 text-muted-foreground">
          В конце всплывающей подсказки есть ссылка на этот раздел или на{" "}
          <Link href="/help" className="text-primary hover:underline">
            оглавление справки
          </Link>
          . Подробные сценарии — в статьях{" "}
          <Link href="/help/start" className="text-primary hover:underline">
            С чего начать
          </Link>
          ,{" "}
          <Link href="/help/generate" className="text-primary hover:underline">
            Сгенерировать варианты
          </Link>{" "}
          и{" "}
          <Link href="/help/variants" className="text-primary hover:underline">
            Карточки вариантов
          </Link>
          .
        </p>
      </section>
    </>
  );
}
