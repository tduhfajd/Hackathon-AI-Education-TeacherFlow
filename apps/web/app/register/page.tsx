import { AuthForm } from "@/components/auth/auth-form";
import { SiteLogo } from "@/components/brand/site-logo";
import { AppPage } from "@/components/layout/app-page";
import { SitePublicFooter } from "@/components/layout/site-public-footer";

export const metadata = {
  title: "Регистрация — TeacherFlow",
};

export default function RegisterPage() {
  return (
    <AppPage centered className="min-h-screen">
      <div className="flex flex-1 flex-col items-center justify-center px-6 py-16">
        <div className="flex w-full max-w-md flex-col items-center gap-8">
          <SiteLogo priority />
          <AuthForm mode="signup" />
          <p className="text-center text-sm text-muted-foreground">
            <a href="/help" className="text-primary underline-offset-4 hover:underline">
              Справка для учителя
            </a>
            {" "}
            — без входа
          </p>
        </div>
      </div>
      <SitePublicFooter />
    </AppPage>
  );
}
