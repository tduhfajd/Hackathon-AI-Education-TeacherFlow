import Link from "next/link";

import { GenerationProgressRailDemo } from "@/components/help/demos/generation-progress-rail-demo";
import { QualityModePickerDemo } from "@/components/help/demos/quality-mode-picker-demo";

export function HelpStartArticle() {
  return (
    <>
      <section>
        <h2 className="text-xl font-semibold">За 30 секунд</h2>
        <p className="mt-2 text-muted-foreground">
          Загрузи эталон → нажми «Сгенерировать» → просмотри карточки → скачай PDF
          или раздай по классу. В шапке можно включить{" "}
          <Link
            href="/help/beginner-mode"
            className="text-primary hover:underline"
          >
            режим новичка
          </Link>{" "}
          — короткие подсказки при наведении на неочевидные кнопки.
        </p>
        <div className="mt-6 space-y-4">
          <QualityModePickerDemo />
          <GenerationProgressRailDemo />
        </div>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Пять шагов</h2>
        <ol className="mt-4 list-decimal space-y-4 pl-5">
          <li>
            <strong className="text-foreground">Зарегистрируйся</strong> на{" "}
            <Link href="/register" className="text-primary hover:underline">
              teacherflow.ru
            </Link>
            . Вход и пароль — как в обычном сервисе.
          </li>
          <li>
            <strong className="text-foreground">Создай задание</strong> на рабочем
            столе: сначала <strong className="text-foreground">класс</strong>, затем
            предмет из каталога школ РФ (в 6 классе — 15 предметов). Математика и
            английский — с полной проверкой; у остальных в списке может быть «бета».
            Дальше — текст условия или файл. Подробнее —{" "}
            <Link
              href="/help/create-task"
              className="text-primary hover:underline"
            >
              Создать задание
            </Link>
            .
          </li>
          <li>
            <strong className="text-foreground">Проверь эталон</strong> — это твоё
            исходное условие. При необходимости отредактируй, запусти анализ и
            (если есть методички) проверку по методматериалам.{" "}
            <Link href="/help/reference" className="text-primary hover:underline">
              Эталон
            </Link>
            .
          </li>
          <li>
            <strong className="text-foreground">Сгенерируй варианты</strong> (от 2
            до 10). Выбери режим: быстрый черновик или полный контроль.{" "}
            <Link href="/help/generate" className="text-primary hover:underline">
              Генерация
            </Link>
            .
          </li>
          <li>
            <strong className="text-foreground">Раздай классу</strong>: PDF, DOCX,
            ссылка для ученика или назначение по списку класса.{" "}
            <Link
              href="/help/export-and-share"
              className="text-primary hover:underline"
            >
              Экспорт и раздача
            </Link>
            .
          </li>
        </ol>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Что дальше</h2>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-muted-foreground">
          <li>
            <Link
              href="/help/beginner-mode"
              className="text-primary hover:underline"
            >
              Режим новичка
            </Link>{" "}
            — подсказки по интерфейсу.
          </li>
          <li>
            <Link href="/help/methodical" className="text-primary hover:underline">
              Методматериалы
            </Link>{" "}
            — методички, КТП, проверка эталона и комплекта.
          </li>
          <li>
            <Link href="/help/variants" className="text-primary hover:underline">
              Карточки вариантов
            </Link>{" "}
            — статусы, доказательство равноценности, правка, перегенерация.
          </li>
          <li>
            <Link
              href="/help/troubleshooting"
              className="text-primary hover:underline"
            >
              Если что-то пошло не так
            </Link>
            .
          </li>
          <li>
            <Link href="/help/glossary" className="text-primary hover:underline">
              Словарь терминов
            </Link>
            .
          </li>
        </ul>
      </section>
    </>
  );
}
