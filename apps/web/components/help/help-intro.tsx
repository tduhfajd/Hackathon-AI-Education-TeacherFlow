import { HELP_TELEGRAM_HANDLE, HELP_TELEGRAM_URL } from "@/lib/help/constants";

/** Hub introduction — tone: «ты», teacher-first (see docs/help-center-spec.md). */
export function HelpIntro() {
  return (
    <div className="rounded-xl border border-border bg-card p-6 sm:p-8">
      <p className="text-lg font-medium text-foreground">Дорогой Учитель,</p>
      <p className="mt-4 leading-relaxed text-muted-foreground">
        Мы понимаем твою боль — подготовка нескольких вариантов одного задания
        отнимает время, которое хочется потратить на учеников, а не на
        копирование условий в Word.{" "}
        <strong className="font-medium text-foreground">TeacherFlow</strong>{" "}
        помогает: ты загружаешь эталон — сервис предлагает варианты той же
        сложности, а ты решаешь, что оставить, подправить и раздать классу.
      </p>
      <p className="mt-4 leading-relaxed text-muted-foreground">
        Эта справка написана простым языком. Здесь нет «для программистов» — только
        то, что видишь на экране. Если что-то непонятно — напиши в Telegram{" "}
        <a
          href={HELP_TELEGRAM_URL}
          className="text-primary underline-offset-4 hover:underline"
          target="_blank"
          rel="noopener noreferrer"
        >
          {HELP_TELEGRAM_HANDLE}
        </a>
        .
      </p>
    </div>
  );
}
