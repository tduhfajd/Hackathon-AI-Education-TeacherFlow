import Link from "next/link";

import { GenerationProgressRailDemo } from "@/components/help/demos/generation-progress-rail-demo";

export function HelpTroubleshootingArticle() {
  return (
    <>
      <p>
        Большинство проблем решаются ожиданием, правкой эталона или повторной
        генерацией. Ниже — частые случаи.
      </p>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Генерация долго идёт</h2>
        <p className="mt-2 text-muted-foreground">
          Режим «Полный» и большое число вариантов (8–10) занимают до минуты и
          дольше. Не закрывай вкладку — статус обновляется сам.
        </p>
        <div className="mt-4">
          <GenerationProgressRailDemo />
        </div>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Ошибка или «Не удалось»</h2>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-muted-foreground">
          <li>Проверь эталон: пустой текст, битый файл, слишком длинное условие.</li>
          <li>Попробуй меньше вариантов или режим «Быстрый».</li>
          <li>Подожди минуту и нажми «Сгенерировать» снова.</li>
        </ul>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Жёлтые и красные метки</h2>
        <p className="mt-2 text-muted-foreground">
          Это не запрет. Жёлтая рамка карточки — мягкое «проверьте вручную»;
          красный вердикт — сильнее расхождение. Открой вариант, прочитай
          условие. Можно{" "}
          <Link href="/help/variants" className="text-primary hover:underline">
            уточнить
          </Link>
          , перегенерировать или поправить вручную.
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">
          Закреплённая фраза всё равно изменилась
        </h2>
        <p className="mt-2 text-muted-foreground">
          Фрагмент в «Не менять» должен совпадать с эталоном{" "}
          <strong className="text-foreground">дословно</strong> (точка, регистр,
          пробелы). «Синонимы» на такие строки не действуют; при нарушении
          вариант может перегенерироваться автоматически. Подробнее — в разделе{" "}
          <Link href="/help/generate" className="text-primary hover:underline">
            Сгенерировать варианты
          </Link>
          .
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Скачать неактивно</h2>
        <p className="mt-2 text-muted-foreground">
          Экспорт доступен, когда комплект в статусе «Готово» или «Частично» и
          проверки на карточках завершены (нет бесконечной «загрузки» на метках).
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Нумерация в списках</h2>
        <p className="mt-2 text-muted-foreground">
          Если в карточке все пункты «1.» — обнови страницу: это могла быть
          старая версия отображения. В редакторе и в PDF нумерация должна быть
          правильной.
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Всё ещё не получается</h2>
        <p className="mt-2 text-muted-foreground">
          Напиши в Telegram — ссылка внизу страницы. Приложи скрин и название
          задания: так быстрее разберёмся.
        </p>
      </section>
    </>
  );
}
