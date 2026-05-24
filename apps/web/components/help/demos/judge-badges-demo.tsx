"use client";

import { HelpUiDemo } from "@/components/help/help-ui-demo";
import { JudgeBadges } from "@/components/variants/judge-badges";
import {
  HELP_MOCK_JUDGES_OK,
  HELP_MOCK_JUDGES_WARN,
} from "@/lib/help/mock-judges";

export function JudgeBadgesDemo() {
  return (
    <div className="space-y-4">
      <HelpUiDemo
        title="Вариант прошёл проверки"
        caption="Зелёные метки — можно смело включать в комплект. Всё равно просмотри условие глазами."
      >
        <JudgeBadges judges={HELP_MOCK_JUDGES_OK} />
      </HelpUiDemo>
      <HelpUiDemo
        title="Нужна твоя проверка"
        caption="Жёлтые или красные метки не блокируют экспорт, но подсказывают, куда смотреть в первую очередь."
      >
        <JudgeBadges judges={HELP_MOCK_JUDGES_WARN} />
      </HelpUiDemo>
    </div>
  );
}
