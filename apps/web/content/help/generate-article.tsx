import Link from "next/link";

import { GenerationProgressRailDemo } from "@/components/help/demos/generation-progress-rail-demo";
import { QualityModePickerDemo } from "@/components/help/demos/quality-mode-picker-demo";
import { VariationPresetsDemo } from "@/components/help/demos/variation-presets-demo";
import { VariationStrategyPickerDemo } from "@/components/help/demos/variation-strategy-picker-demo";

export function HelpGenerateArticle() {
  return (
    <>
      <p>
        На странице задания, в блоке «Сгенерированные варианты», выбери
        количество (от 2 до 10), настройки ниже — и нажми «Сгенерировать».
      </p>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Режим проверки</h2>
        <QualityModePickerDemo />
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Что менять в вариантах</h2>
        <VariationPresetsDemo />
        <div className="mt-4">
          <VariationStrategyPickerDemo />
        </div>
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

      <section className="mt-8">
        <h2 className="text-xl font-semibold">Перед первой генерацией</h2>
        <p className="mt-2 text-muted-foreground">
          Убедись, что{" "}
          <Link href="/help/reference" className="text-primary hover:underline">
            эталон
          </Link>{" "}
          верный. При желании запусти анализ эталона — так понятнее, что
          система будет менять.
        </p>
      </section>
    </>
  );
}
