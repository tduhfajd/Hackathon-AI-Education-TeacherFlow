import Link from "next/link";

import { SiteLogo } from "@/components/brand/site-logo";
import { AppPage, AppPageContainer } from "@/components/layout/app-page";
import { Button } from "@/components/ui/button";

export default function ShareIndexPage() {
  return (
    <AppPage>
      <AppPageContainer className="max-w-lg py-16">
        <SiteLogo href="https://teacherflow.ru" />
        <p className="mt-6 text-xs uppercase tracking-wide text-muted-foreground">
          Раздатка для ученика
        </p>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight">
          Откройте ссылку от учителя
        </h1>
        <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
          На этой странице нет задания — нужна персональная ссылка, которую
          учитель отправил вам в чате или на почте. Она выглядит примерно так:{" "}
          <span className="font-mono text-xs text-foreground">
            …/share/abc123xyz
          </span>
        </p>
        <ul className="mt-4 list-inside list-disc space-y-1 text-sm text-muted-foreground">
          <li>В ссылке есть код после слова share — без него страница не откроется</li>
          <li>Ответы и эталон в ссылке не показываются</li>
          <li>Можно скачать PDF или DOCX для работы офлайн</li>
        </ul>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link href="https://teacherflow.ru">
            <Button type="button">Сайт для учителей</Button>
          </Link>
          <Link href="https://teacherflow.ru/help">
            <Button type="button" variant="outline">
              Справка
            </Button>
          </Link>
        </div>
        <p className="mt-10 text-center text-xs text-muted-foreground">
          TeacherFlow · хакатон «ИИ для образования»
        </p>
      </AppPageContainer>
    </AppPage>
  );
}
