export function HelpGlossaryArticle() {
  return (
    <>
      <p className="text-muted-foreground">
        Короткий словарь — без технических терминов. Подробные сценарии — в
        остальных разделах справки.
      </p>

      <dl className="mt-8 space-y-6">
        <div>
          <dt className="font-semibold text-foreground">Эталон</dt>
          <dd className="mt-1 text-muted-foreground">
            Исходное задание, которое ты загрузил или набрал. Все варианты
            отталкиваются от него.
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-foreground">Комплект вариантов</dt>
          <dd className="mt-1 text-muted-foreground">
            Набор из 2–10 вариантов одного задания, созданный одной кнопкой
            «Сгенерировать».
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-foreground">Быстрый режим</dt>
          <dd className="mt-1 text-muted-foreground">
            Черновик за короткое время; проверки проще. Удобно набросать идеи.
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-foreground">Полный режим</dt>
          <dd className="mt-1 text-muted-foreground">
            Дольше, но строже три проверки: структура, сложность, уникальность.
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-foreground">Три проверки</dt>
          <dd className="mt-1 text-muted-foreground">
            Структура — похож ли вариант на эталон по шагам. Сложность — не
            легче и не тяжелее эталона. Уникальность — варианты не копии друг
            друга.
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-foreground">Стратегия вариации</dt>
          <dd className="mt-1 text-muted-foreground">
            Что именно менять: числа, контекст (сюжет), перефразирование.
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-foreground">Уточнить</dt>
          <dd className="mt-1 text-muted-foreground">
            Доработать один вариант по твоей короткой инструкции.
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-foreground">Перегенерировать</dt>
          <dd className="mt-1 text-muted-foreground">
            Заменить вариант новым с нуля (если ты его не правил вручную).
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-foreground">Раздать классу</dt>
          <dd className="mt-1 text-muted-foreground">
            Назначить варианты ученикам из списка класса.
          </dd>
        </div>
      </dl>
    </>
  );
}
