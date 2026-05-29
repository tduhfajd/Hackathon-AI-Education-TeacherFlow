import Link from "next/link";

import { ReferenceAnalysisDemo } from "@/components/help/demos/reference-analysis-demo";
import { ReferenceAnalysisResultDemo } from "@/components/help/demos/reference-analysis-result-demo";

export function HelpReferenceArticle() {
  return (
    <>
      <p>
        <strong>Эталон</strong> — это твоё исходное задание: то, что ты загрузил
        или набрал при создании. Все варианты строятся от него. Система старается
        сохранить <strong>сложность и структуру решения</strong>, меняя числа,
        сюжет или формулировки — в зависимости от настроек на странице{" "}
        <Link href="/help/generate" className="text-primary hover:underline">
          генерации
        </Link>
        .
      </p>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Редактирование</h2>
        <p className="mt-2 text-muted-foreground">
          Нажми на текст эталона — откроется редактор. Правки сохраняются
          автоматически; когда закончишь, нажми «Готово». Опечатки и неточности
          в эталоне почти всегда попадают во все варианты — лучше поправить до
          первой генерации.
        </p>
        <p className="mt-3 text-muted-foreground">
          Если ты <strong>сильно переписал</strong> условие (другая задача,
          другой класс сложности), нажми «Проанализировать эталон» заново — иначе
          старый «профиль» задания может не совпасть с новым текстом.
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Зачем нужен анализ эталона</h2>
        <p className="mt-2 text-muted-foreground">
          Анализ — это <strong>подготовка к генерации</strong>, не оценка в
          баллах и не проверка для ученика. Перед тем как нажать «Сгенерировать»,
          система один раз «разбирает» эталон и показывает, как она его поняла.
        </p>
        <ul className="mt-4 list-disc space-y-2 pl-5 text-muted-foreground">
          <li>
            <strong className="text-foreground">Понять, подходит ли задание</strong>{" "}
            для автоматических вариантов: одношаговая арифметика обычно
            варируется легко; размытое «ответьте устно» — хуже.
          </li>
          <li>
            <strong className="text-foreground">Увидеть, что можно менять</strong>{" "}
            (числа, контекст, формулировки) — и согласовать это с галочками
            «Стратегии вариации» ниже на странице задания.
          </li>
          <li>
            <strong className="text-foreground">Увидеть инварианты</strong> — что
            система сама постарается не трогать (тип задачи, ключевые термины).
            Если что-то важно для тебя лично, но не попало в список — добавь в
            блок «Не менять фрагменты условия» при генерации (см.{" "}
            <Link href="/help/generate" className="text-primary hover:underline">
              Сгенерировать варианты
            </Link>
            ).
          </li>
          <li>
            <strong className="text-foreground">Сверить уровень сложности</strong>{" "}
            — число шагов, порядок величин, для английского — ориентир по CEFR.
            Это та же «линейка», по которой потом судьи сравнивают варианты с
            эталоном.
          </li>
        </ul>
        <p className="mt-4 text-sm text-muted-foreground">
          Анализ необязателен: можно сразу генерировать. Но если варианты
          получаются «не те» (слишком лёгкие, другой тип задачи), начни с
          эталона и повторного анализа — часто быстрее, чем перегенерировать
          десять карточек.
        </p>
      </section>

      <ReferenceAnalysisDemo />
      <div className="mt-6">
        <ReferenceAnalysisResultDemo />
      </div>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Как пользоваться</h2>
        <ol className="mt-3 list-decimal space-y-2 pl-5 text-muted-foreground">
          <li>Проверь и при необходимости отредактируй текст эталона.</li>
          <li>
            Нажми <strong className="text-foreground">«Проанализировать эталон»</strong>{" "}
            под блоком эталона.
          </li>
          <li>
            Прочитай «Вариативные элементы» и «Инварианты». Если инварианты
            пустые — система менее уверена; имеет смысл закрепить важные фразы
            вручную при генерации.
          </li>
          <li>
            Перейди к настройкам генерации: пресеты, стратегии, при необходимости
            — диапазон чисел и закреплённые фрагменты.
          </li>
        </ol>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Что показывает каждое поле</h2>
        <dl className="mt-4 space-y-4 text-muted-foreground">
          <div>
            <dt className="font-semibold text-foreground">Предметная область</dt>
            <dd className="mt-1">
              Предмет из каталога (математика, английский, биология и др.) — от
              него зависят проверки и подсказки анализатора. Для английского в
              профиле может быть явный CEFR; для остальных предметов сложность
              текста показывается по-русски («стандартные школьные
              формулировки»), без кодов вроде B1.
            </dd>
          </div>
          <div>
            <dt className="font-semibold text-foreground">Тип задания</dt>
            <dd className="mt-1">
              Например, задача с числовым ответом или с выбором — чтобы варианты
              оставались того же формата.
            </dd>
          </div>
          <div>
            <dt className="font-semibold text-foreground">
              Уровень сложности эталона
            </dt>
            <dd className="mt-1">
              Сводка: шаги решения, уровень по Блуму, сложность формулировок
              (для английского — CEFR, для остальных — школьные уровни текста).
              Это ориентир для судей «сложность», не оценка ученика.
            </dd>
          </div>
          <div>
            <dt className="font-semibold text-foreground">Вариативные элементы</dt>
            <dd className="mt-1">
              Что генератор <strong>имеет право</strong> менять (операции, числа,
              грамматические цели и т.д.), если ты включил соответствующие
              стратегии.
            </dd>
          </div>
          <div>
            <dt className="font-semibold text-foreground">
              Инварианты (не менять)
            </dt>
            <dd className="mt-1">
              Что система <strong>сама</strong> постарается сохранить. Это мягкие
              правила из анализа; для жёсткого «дословно как в эталоне» используй
              «Не менять фрагменты условия» на панели генерации.
            </dd>
          </div>
        </dl>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Проверка по методматериалам</h2>
        <p className="mt-2 text-muted-foreground">
          Если ты загрузил методичку или КТП в раздел{" "}
          <Link href="/help/methodical" className="text-primary hover:underline">
            Методматериалы
          </Link>
          , под блоком анализа появится панель{" "}
          <strong className="text-foreground">
            «Проверка эталона по методматериалам»
          </strong>
          . Это советник до генерации: тема, сложность, термины, формат ответа.
          Результат не блокирует «Сгенерировать».
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Дальше</h2>
        <p className="mt-2 text-muted-foreground">
          Когда эталон готов —{" "}
          <Link href="/help/generate" className="text-primary hover:underline">
            настрой и запусти генерацию вариантов
          </Link>
          .
        </p>
      </section>
    </>
  );
}
