import Link from "next/link";
import type { ReactNode } from "react";

import { SiteLogo } from "@/components/brand/site-logo";
import { AppPage, AppPageContainer } from "@/components/layout/app-page";
import { Button } from "@/components/ui/button";

type ShareStudentChromeProps = {
  title: string;
  description: ReactNode;
  children?: ReactNode;
};

export function ShareStudentChrome({
  title,
  description,
  children,
}: ShareStudentChromeProps) {
  return (
    <AppPage>
      <AppPageContainer className="max-w-lg py-16">
        <SiteLogo href="https://teacherflow.ru" />
        <p className="mt-6 text-xs uppercase tracking-wide text-muted-foreground">
          Раздатка для ученика
        </p>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight">{title}</h1>
        <div className="mt-3 text-sm leading-relaxed text-muted-foreground">
          {description}
        </div>
        {children}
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
