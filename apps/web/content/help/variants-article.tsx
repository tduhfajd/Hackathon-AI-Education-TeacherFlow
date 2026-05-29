import Link from "next/link";

import { JudgeBadgesDemo } from "@/components/help/demos/judge-badges-demo";
import { VariantCardActionsDemo } from "@/components/help/demos/variant-card-actions-demo";
import { VerdictHeaderDemo } from "@/components/help/demos/verdict-header-demo";
import { ViewModeToggleDemo } from "@/components/help/demos/view-mode-toggle-demo";

export function HelpVariantsArticle() {
  return (
    <>
      <p>
        После генерации каждый вариант — отдельная <strong>карточка</strong>.
        Сверху номер и метки проверки, ниже — условие (как увидит ученик).
      </p>

      <VerdictHeaderDemo />
      <ViewModeToggleDemo />
      <JudgeBadgesDemo />

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Что означают метки</h2>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-muted-foreground">
          <li>
            <strong className="text-foreground">Можно принять</strong> — три
            проверки в порядке: структура, сложность, уникальность.
          </li>
          <li>
            <strong className="text-foreground">Проверь вручную</strong> — что-то
            на грани; карточка может быть с мягкой жёлтой рамкой (это не
            запрет). Прочитай условие и ответ, наведи на бейджи судей.
          </li>
          <li>
            <strong className="text-foreground">Лучше перегенерировать</strong> —
            сильное расхождение; проще новый вариант, чем править вручную.
          </li>
        </ul>
        <p className="mt-3 text-sm text-muted-foreground">
          В режиме «Быстрый» подписи говорят про автопроверки; в «Полном» —
          те же три оси, но строже.
        </p>
      </section>

      <VariantCardActionsDemo />

      <section className="mt-8">
        <h2 className="text-xl font-semibold">
          Почему эти варианты равноценны
        </h2>
        <p className="mt-2 text-muted-foreground">
          Над карточками — блок доказательства равноценности: сводка по комплекту,
          отпечаток сложности по осям (эталон и варианты на одной шкале) и
          заключения судей в полном режиме. Зелёная зона — допустимое отклонение от
          эталона; если ось вне зоны, будет пометка «вне зоны».
        </p>
        <p className="mt-3 text-sm text-muted-foreground">
          Это объяснение для учителя, не оценка ученика. В{" "}
          <Link href="/help/beginner-mode" className="text-primary hover:underline">
            режиме новичка
          </Link>{" "}
          на блок можно навести курсор — появится короткая подсказка.
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">
          Проверка комплекта по методматериалам
        </h2>
        <p className="mt-2 text-muted-foreground">
          Рядом с доказательством равноценности — панель методсоветника для
          готового набора. Система подберёт загруженные методички по предмету и
          классу или ты выберешь их вручную. Советник совещательный: экспорт PDF
          не блокируется.
        </p>
        <p className="mt-3 text-sm text-muted-foreground">
          Подробнее —{" "}
          <Link href="/help/methodical" className="text-primary hover:underline">
            Методматериалы
          </Link>
          .
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Удалить вариант</h2>
        <p className="mt-2 text-muted-foreground">
          Кнопка <strong className="text-foreground">«Удалить»</strong> убирает
          карточку из комплекта. В наборе должно остаться{" "}
          <strong className="text-foreground">не меньше двух</strong> вариантов.
          Удобно, если один вариант явно не подошёл, а остальные уже готовы к
          раздаче.
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Формулы в ответе</h2>
        <p className="mt-2 text-muted-foreground">
          В математике ответы с дробями и степенями отображаются как формулы
          (как в учебнике), в том числе в PDF. Если формула выглядит странно —
          поправь ответ вручную в редакторе карточки.
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Правка вручную</h2>
        <p className="mt-2 text-muted-foreground">
          Клик по тексту варианта — редактор, как у эталона. После правки на
          карточке может появиться пометка «отредактировано»; перегенерация для
          этого варианта тогда недоступна — чтобы не затереть твои правки.
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Уточнить и перегенерировать</h2>
        <p className="mt-2 text-muted-foreground">
          <strong>Уточнить</strong> — короткая инструкция ИИ («сделай проще»,
          «другие имена»). <strong>Перегенерировать</strong> — новый вариант с
          нуля в том же комплекте. Подробнее про ошибки —{" "}
          <Link
            href="/help/troubleshooting"
            className="text-primary hover:underline"
          >
            Если что-то пошло не так
          </Link>
          .
        </p>
      </section>
    </>
  );
}
