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
            Галочка в блоке «Стратегии вариации»: числа, контекст, синонимы,
            порядок условий, имена и единицы, порядок шагов. Подробно — в разделе
            «Сгенерировать варианты».
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-foreground">Анализ эталона</dt>
          <dd className="mt-1 text-muted-foreground">
            Разбор исходного задания до генерации: тип задачи, сложность, что
            можно менять и инварианты. Не оценка ученика — подсказка для настройки.
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-foreground">Режим новичка</dt>
          <dd className="mt-1 text-muted-foreground">
            Галочка в шапке: при наведении на неочевидные элементы показываются
            короткие подсказки. Сохраняется в браузере.
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-foreground">
            Не менять фрагменты условия
          </dt>
          <dd className="mt-1 text-muted-foreground">
            Фразы из эталона, которые должны остаться дословно во всех вариантах
            (ввод по строкам или «+ из выделения»). Синонимы их не переписывают;
            при нарушении возможна автоперегенерация.
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-foreground">Инвариант</dt>
          <dd className="mt-1 text-muted-foreground">
            Элемент условия, который система сама старается не менять (виден после
            анализа эталона). Для жёсткого запрета — закрепи фрагмент вручную.
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-foreground">Repair (автопочинка)</dt>
          <dd className="mt-1 text-muted-foreground">
            Автоматическая перегенерация варианта, если не прошла проверка
            (например, совпал ответ с другим вариантом при включённой галочке).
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
          <dt className="font-semibold text-foreground">Удалить вариант</dt>
          <dd className="mt-1 text-muted-foreground">
            Убрать карточку из комплекта. В наборе остаётся минимум два варианта.
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-foreground">Раздать классу</dt>
          <dd className="mt-1 text-muted-foreground">
            Назначить варианты ученикам из списка класса.
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-foreground">Бета-предмет</dt>
          <dd className="mt-1 text-muted-foreground">
            Предмет вне демо-набора «математика / английский»: варианты
            генерируются, но проверка сложности мягче и опирается на общую
            методику семьи (биология, история, литература и т.д.). В форме и на
            карточках это помечено словом «бета».
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-foreground">Методматериалы</dt>
          <dd className="mt-1 text-muted-foreground">
            Твои методички, КТП, критерии оценивания — загружаются в отдельном
            разделе и используются советником при проверке эталона или комплекта.
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-foreground">
            Доказательство равноценности
          </dt>
          <dd className="mt-1 text-muted-foreground">
            Блок на странице задания после генерации: отпечаток по осям сложности
            и заключения судей — объясняет, почему варианты сопоставимы с эталоном.
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-foreground">Отпечаток сложности</dt>
          <dd className="mt-1 text-muted-foreground">
            Наглядное сравнение эталона и вариантов по пяти осям профиля (шаги,
            операции, Блум, лексика, форма ответа) с зоной допуска.
          </dd>
        </div>
        <div>
          <dt className="font-semibold text-foreground">Каталог предметов</dt>
          <dd className="mt-1 text-muted-foreground">
            Список предметов по классу (1–11) по федеральной программе. Состав
            списка зависит от выбранного класса: не все предметы есть в каждом
            году обучения.
          </dd>
        </div>
      </dl>
    </>
  );
}
