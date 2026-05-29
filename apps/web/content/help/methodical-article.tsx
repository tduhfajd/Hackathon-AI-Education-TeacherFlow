import Link from "next/link";

export function HelpMethodicalArticle() {
  return (
    <>
      <p>
        Раздел <strong>Методматериалы</strong> — это твоя библиотека методичек,
        КТП, критериев оценивания и школьных требований. Один раз загрузил — потом
        можно проверять эталон и готовый комплект вариантов на соответствие этим
        документам.
      </p>
      <p className="mt-2 text-sm text-muted-foreground">
        Проверка <strong>совещательная</strong>: система даёт рекомендации, но не
        блокирует генерацию и не мешает экспорту PDF.
      </p>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Где найти</h2>
        <p className="mt-2 text-muted-foreground">
          Пункт <strong className="text-foreground">«Методматериалы»</strong> в
          главном меню (иконка книги). На странице — форма загрузки сверху и
          список материалов с поиском и фильтрами ниже.
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Загрузка материала</h2>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-muted-foreground">
          <li>
            Формат: <strong className="text-foreground">TXT или DOCX</strong>, до
            2 МБ (~3000 символов текста достаточно для демо).
          </li>
          <li>
            Укажи <strong className="text-foreground">название</strong>,{" "}
            <strong className="text-foreground">тип</strong> (методичка, КТП,
            критерии оценивания, рабочая программа и т.д.) и{" "}
            <strong className="text-foreground">область</strong>: общий материал
            или привязка к предмету и классу.
          </li>
          <li>
            Поле <strong className="text-foreground">«Тема / раздел»</strong> —
            свободный текст, например «Отношения и пропорции» или «Клетка и
            бактерии».
          </li>
        </ul>
        <p className="mt-3 text-sm text-muted-foreground">
          Материал можно скачать обратно, отредактировать метаданные или удалить.
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Два контура проверки</h2>
        <p className="mt-2 text-muted-foreground">
          Проверки независимы друг от друга и от кнопки «Сгенерировать».
        </p>
        <dl className="mt-4 space-y-4 text-muted-foreground">
          <div>
            <dt className="font-semibold text-foreground">
              1. Эталон (до генерации)
            </dt>
            <dd className="mt-1">
              На странице задания, под блоком анализа эталона — панель{" "}
              <strong>«Проверка эталона по методматериалам»</strong>. Помогает
              подготовить исходное задание: тема, сложность, термины, формат
              ответа, критерии, дидактическая цель.
            </dd>
          </div>
          <div>
            <dt className="font-semibold text-foreground">
              2. Комплект вариантов (после генерации)
            </dt>
            <dd className="mt-1">
              Когда варианты готовы — блок{" "}
              <strong>«Проверка комплекта по методматериалам»</strong> рядом с
              доказательством равноценности. Сравнивает весь набор с теми же
              материалами.
            </dd>
          </div>
        </dl>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Как выбрать материалы для проверки</h2>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-muted-foreground">
          <li>
            <strong className="text-foreground">Автоматически</strong> — система
            подберёт общие материалы и материалы по предмету и классу задания (до
            5 штук).
          </li>
          <li>
            <strong className="text-foreground">Вручную</strong> — отметь
            конкретные документы из списка.
          </li>
        </ul>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Как читать результат</h2>
        <p className="mt-2 text-muted-foreground">
          Советник выдаёт общую оценку и список замечаний по осям: тема, сложность,
          термины, формат ответа, критерии оценивания, дидактическая цель. Каждое
          замечание — рекомендация, не запрет.
        </p>
        <p className="mt-3 text-sm text-muted-foreground">
          Если проверка не удалась (сбой модели), панель покажет пустой результат —
          генерация и экспорт при этом не страдают.
        </p>
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Связанные разделы</h2>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-muted-foreground">
          <li>
            <Link href="/help/reference" className="text-primary hover:underline">
              Эталон
            </Link>{" "}
            — анализ и подготовка до генерации.
          </li>
          <li>
            <Link href="/help/variants" className="text-primary hover:underline">
              Карточки вариантов
            </Link>{" "}
            — доказательство равноценности и проверка комплекта.
          </li>
        </ul>
      </section>
    </>
  );
}
