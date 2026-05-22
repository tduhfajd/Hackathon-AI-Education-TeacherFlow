import { AuthForm } from "@/components/auth/auth-form";
import { SiteLogo } from "@/components/brand/site-logo";
import { AppPage } from "@/components/layout/app-page";

export const metadata = {
  title: "Регистрация — TeacherFlow",
};

export default function RegisterPage() {
  return (
    <AppPage centered className="items-center justify-center px-6 py-16">
      <div className="flex w-full max-w-md flex-col items-center gap-8">
        <SiteLogo priority />
        <AuthForm mode="signup" />
      </div>
    </AppPage>
  );
}
