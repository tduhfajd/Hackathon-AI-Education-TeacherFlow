import Link from "next/link";

import { GenerationProgressRailDemo } from "@/components/help/demos/generation-progress-rail-demo";
import { LockedFragmentsDemo } from "@/components/help/demos/locked-fragments-demo";
import { NumberRangeDemo } from "@/components/help/demos/number-range-demo";
import { QualityModePickerDemo } from "@/components/help/demos/quality-mode-picker-demo";
import { UniqueAnswersDemo } from "@/components/help/demos/unique-answers-demo";
import { VariationPresetsDemo } from "@/components/help/demos/variation-presets-demo";
import { VariationStrategyPickerDemo } from "@/components/help/demos/variation-strategy-picker-demo";

export function HelpGenerateArticle() {
  return (
    <>
      <p>
        На странице задания, в блоке «Сгенерированные варианты», выбери количество
        (от 2 до 10), настройки ниже — и нажми «Сгенерировать». Сначала убедись,
        что{" "}
        <Link href="/help/reference" className="text-primary hover:underline">
          эталон
        </Link>{" "}
        верный; при сомнениях запусти{" "}
        <Link href="/help/reference" className="text-primary hover:underline">
          анализ эталона
        </Link>{" "}
        — так проще согласовать стратегии с тем, что система считает «можно
        менять» и «не трогать».
      </p>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Режим проверки</h2>
        <QualityModePickerDemo />
        <p className="mt-3 text-sm text-muted-foreground">
          <strong className="text-foreground">Быстрый</strong> — черновик за
          короткое время, проверки проще. <strong className="text-foreground">
            Полный
          </strong>{" "}
          — дольше, но строже три проверки на каждом варианте (структура,
          сложность, уникальность). Для контрольной на класс обычно уместен
          полный режим.
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Быстрые пресеты</h2>
        <VariationPresetsDemo />
        <p className="mt-3 text-muted-foreground">
          Пресеты — один клик вместо нескольких галочек. После выбора пресета
          можно вручную добавить или снять отдельные стратегии в списке ниже.
          Должна остаться <strong className="text-foreground">хотя бы одна</strong>{" "}
          стратегия — иначе кнопка «Сгенерировать» не активна.
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Стратегии вариации — подробно</h2>
        <p className="mt-2 text-muted-foreground">
          Стратегии говорят генератору, <strong>что именно</strong> менять в
          каждом варианте. Они попадают в инструкцию модели вместе с профилем
          эталона. Ниже — каждая стратегия отдельно: когда включать, что
          получится, на что смотреть после генерации.
        </p>
        <VariationStrategyPickerDemo />

        <div className="mt-6 space-y-6 text-muted-foreground">
          <div>
            <h3 className="text-base font-semibold text-foreground">Числа</h3>
            <p className="mt-2">
              Меняются <strong>числовые данные и ответ</strong>, тип задачи и
              порядок величин остаются как у эталона (не превращаем задачу на
              десятки в задачу на тысячи без необходимости).
            </p>
            <p className="mt-2 text-sm">
              <strong className="text-foreground">Когда включать:</strong>{" "}
              арифметика, уравнения, геометрия с числами, любые задачи с
              числовым ответом.
            </p>
            <p className="mt-1 text-sm">
              <strong className="text-foreground">Пример:</strong> стороны 3, 4, 5
              → 6, 8, 10; способ решения тот же.
            </p>
            <p className="mt-1 text-sm">
              <strong className="text-foreground">Риск:</strong> без ограничения
              диапазона чисел модель может «уплыть» по сложности — используй
              блок «Ограничить диапазон чисел» для математики.
            </p>
          </div>

          <div>
            <h3 className="text-base font-semibold text-foreground">Контекст</h3>
            <p className="mt-2">
              Меняется <strong>сюжет</strong>: имена, предметы, обстановка
              («поезд» → «автобус», «яблоки» → «тетради»). Число шагов решения и
              логика задачи сохраняются.
            </p>
            <p className="mt-2 text-sm">
              <strong className="text-foreground">Когда включать:</strong>{" "}
              текстовые задачи, сюжетные формулировки, когда важно, чтобы
              варианты <em>выглядели</em> разными для учеников.
            </p>
            <p className="mt-1 text-sm">
              <strong className="text-foreground">Не путать с:</strong> «Имена и
              единицы» — там точечная замена имён/единиц без смены всего сюжета.
            </p>
          </div>

          <div>
            <h3 className="text-base font-semibold text-foreground">Синонимы</h3>
            <p className="mt-2">
              <strong>Перефразирование</strong> неключевых слов: другие глаголы и
              связки, тот же смысл. Математические термины и закреплённые
              фрагменты не трогаются.
            </p>
            <p className="mt-2 text-sm">
              <strong className="text-foreground">Когда включать:</strong> когда
              нужны варианты «другими словами» при той же задаче; полезно для
              английского и развёрнутых условий.
            </p>
            <p className="mt-1 text-sm">
              <strong className="text-foreground">Риск:</strong> случайная замена
              важного термина — если термин критичен, закрепи фразу в «Не менять
              фрагменты условия».
            </p>
          </div>

          <div>
            <h3 className="text-base font-semibold text-foreground">
              Порядок условий
            </h3>
            <p className="mt-2">
              Те же смысловые части условия, но <strong>другая последовательность</strong>{" "}
              в тексте (пункты а), б), в) переставлены).
            </p>
            <p className="mt-2 text-sm">
              <strong className="text-foreground">Когда включать:</strong>{" "}
              многочастные условия, списки данных, когда порядок чтения не
              влияет на суть решения.
            </p>
            <p className="mt-1 text-sm">
              <strong className="text-foreground">Риск:</strong> если от порядка
              зависит ход решения — лучше не включать или закрепить связующие
              фразы.
            </p>
          </div>

          <div>
            <h3 className="text-base font-semibold text-foreground">
              Имена и единицы
            </h3>
            <p className="mt-2">
              Замена <strong>имён, названий предметов, единиц измерения</strong>{" "}
              (км → м, Петя → Маша) при той же структуре задания.
            </p>
            <p className="mt-2 text-sm">
              <strong className="text-foreground">Когда включать:</strong> лёгкая
              «косметика» вариантов без полной смены сюжета; хорошо сочетается с
              «Числа».
            </p>
          </div>

          <div>
            <h3 className="text-base font-semibold text-foreground">
              Порядок шагов
            </h3>
            <p className="mt-2">
              В формулировке <strong>переставляются шаги</strong>, которые уже
              названы в условии (без добавления новых действий). Число шагов из
              профиля эталона сохраняется.
            </p>
            <p className="mt-2 text-sm">
              <strong className="text-foreground">Когда включать:</strong>{" "}
              многошаговые инструкции «сначала… затем…», когда важна вариативность
              подачи, а не новая математика.
            </p>
            <p className="mt-1 text-sm">
              <strong className="text-foreground">Риск:</strong> путаница у
              слабых учеников — проверь карточки вручную.
            </p>
          </div>
        </div>

        <p className="mt-6 text-sm text-muted-foreground">
          Сочетания: «Только числа» в пресете = одна галочка «Числа». «Полная
          вариация» включает числа, контекст и синонимы; расширенные стратегии
          (порядок, имена, шаги) добавляются вручную при необходимости.
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Дополнительные настройки</h2>
        <p className="mt-2 text-muted-foreground">
          Три блока под стратегиями — то, что на твоём скриншоте. Они уточняют
          генерацию поверх галочек и анализа эталона.
        </p>

        <h3 className="mt-6 text-base font-semibold text-foreground">
          Ограничить диапазон чисел
        </h3>
        <p className="mt-2 text-muted-foreground">
          Только для <strong className="text-foreground">математики</strong>.
          Задаёт минимум, максимум и тип чисел: целые, десятичные или дроби.
          Генератор подбирает значения в этих рамках — чтобы варианты не стали
          неожиданно сложнее эталона (например, сотни вместо десятков).
        </p>
        <div className="mt-4">
          <NumberRangeDemo />
        </div>
        <p className="mt-3 text-sm text-muted-foreground">
          Если галочка снята, числа подбираются «в духе эталона» по профилю
          сложности, без жёстких границ.
        </p>

        <h3 className="mt-8 text-base font-semibold text-foreground">
          Не менять фрагменты условия
        </h3>
        <p className="mt-2 text-muted-foreground">
          Это <strong>твои жёсткие правила</strong>, важнее общих подсказок
          анализа. В каждом варианте указанные куски текста должны совпасть с
          эталоном <strong>дословно</strong> (до 20 фрагментов, каждый — строка
          в поле).
        </p>
        <p className="mt-3 text-muted-foreground">
          <strong className="text-foreground">Зачем:</strong> сохранить формулировку
          задания («Найдите площадь…»), название темы, ссылку на рисунок, фразу
          из методички, тип ответа в условии — всё, что модель не должна
          переписать.
        </p>
        <p className="mt-3 text-muted-foreground">
          <strong className="text-foreground">Как пользоваться:</strong>
        </p>
        <ol className="mt-2 list-decimal space-y-2 pl-5 text-muted-foreground">
          <li>
            Введи фрагмент <strong>по одному на строку</strong> в текстовое поле
            (как в подсказке «Найдите площадь треугольника»).
          </li>
          <li>
            Или выдели нужный текст <strong>в эталоне</strong> мышью и нажми{" "}
            <strong className="text-foreground">«+ из выделения»</strong> — фраза
            добавится в список. Выделение должно быть точной копией куска из
            эталона, иначе кнопка не сработает.
          </li>
          <li>
            Убери лишние строки и нажми вне поля — список сохранится при
            генерации.
          </li>
        </ol>
        <div className="mt-4">
          <LockedFragmentsDemo />
        </div>
        <p className="mt-3 text-sm text-muted-foreground">
          Отличие от «Инвариантов» в анализе эталона: инварианты — что система{" "}
          <em>сама</em> решила не менять; закреплённые фрагменты — что{" "}
          <em>ты</em> приказал не менять. Оба могут работать вместе.
        </p>
        <p className="mt-3 text-sm text-muted-foreground">
          Стратегия «Синонимы» <strong className="text-foreground">не</strong>{" "}
          переписывает закреплённые строки. Если фраза всё равно изменилась,
          вариант получит замечание по структуре и может уйти на автоматическую
          перегенерацию — проверь, что фрагмент в списке совпадает с эталоном
          буква в букву (включая точку и регистр).
        </p>

        <h3 className="mt-8 text-base font-semibold text-foreground">
          Требовать разные ответы у вариантов
        </h3>
        <p className="mt-2 text-muted-foreground">
          По умолчанию включено. Если у двух вариантов <strong>совпал ответ</strong>{" "}
          (число, выражение и т.д.), система отправит один из них на{" "}
          <strong className="text-foreground">автоматический repair</strong> —
          попытку перегенерировать, пока ответы не разойдутся.
        </p>
        <div className="mt-4">
          <UniqueAnswersDemo />
        </div>
        <p className="mt-3 text-muted-foreground">
          <strong className="text-foreground">Снять галочку</strong>, если тебе
          допустимы одинаковые ответы при разных условиях (редко, но бывает:
          разные формулировки, тот же числовой результат).{" "}
          <strong className="text-foreground">Дубликаты формулировок</strong>{" "}
          (почти одинаковый текст у двух вариантов) проверяются в любом случае —
          это отдельная проверка «уникальность».
        </p>
        <p className="mt-2 text-sm text-muted-foreground">
          Для контрольной, где ученики не должны списать один ответ с соседа,
          галочку лучше оставить включённой.
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Пока идёт генерация</h2>
        <GenerationProgressRailDemo />
        <p className="mt-3 text-sm text-muted-foreground">
          Карточки могут появиться до окончания всех проверок — метки на них
          обновятся. Подробнее —{" "}
          <Link href="/help/variants" className="text-primary hover:underline">
            Карточки вариантов
          </Link>
          .
        </p>
      </section>
    </>
  );
}
