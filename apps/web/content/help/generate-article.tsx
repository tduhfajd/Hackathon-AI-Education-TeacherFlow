import { QualityModePickerDemo } from "@/components/help/demos/quality-mode-picker-demo";

/** Early content for /help/generate — demonstrates live UI embed. */
export function HelpGenerateArticle() {
  return (
    <>
      <p>
        На странице задания, под заголовком «Сгенерированные варианты», ты
        выбираешь количество (от 2 до 10) и настройки ниже — затем нажимаешь
        «Сгенерировать».
      </p>
      <p>
        <strong>Быстрый</strong> режим — черновик за минуту: удобно посмотреть
        идеи и поправить руками. <strong>Полный</strong> — дольше, зато система
        строже сравнивает варианты с эталоном (структура, сложность,
        уникальность).
      </p>
      <QualityModePickerDemo />
      <p className="text-sm text-muted-foreground">
        Остальные настройки (стратегии, диапазон чисел, неизменяемые фрагменты) —
        допишем в этой статье на следующем шаге.
      </p>
    </>
  );
}
