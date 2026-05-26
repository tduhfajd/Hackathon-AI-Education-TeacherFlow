"use client";

import { BeginnerHint } from "@/components/beginner-mode/beginner-hint";
import { BeginnerModeToggle } from "@/components/beginner-mode/beginner-mode-toggle";
import { HelpUiDemo } from "@/components/help/help-ui-demo";
import { QualityModePicker } from "@/components/variants/quality-mode-picker";
import { BeginnerModeDemoScope } from "@/lib/beginner-mode";

/** Interactive help block: hover controls to see tooltips. */
export function BeginnerModeDemo() {
  return (
    <BeginnerModeDemoScope>
      <HelpUiDemo
        interactive
        title="Режим новичка в действии"
        caption="Наведи курсор на галочку или на блок «Режим проверки» — появится подсказка. На сайте подсказки видны только при включённом режиме."
      >
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start">
          <BeginnerModeToggle />
          <div className="min-w-0 flex-1">
            <BeginnerHint hintId="quality-mode">
              <QualityModePicker value="full" onChange={() => {}} />
            </BeginnerHint>
          </div>
        </div>
      </HelpUiDemo>
    </BeginnerModeDemoScope>
  );
}
