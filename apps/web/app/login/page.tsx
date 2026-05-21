import { AuthForm } from "@/components/auth/auth-form";
import { SiteLogo } from "@/components/brand/site-logo";

export const metadata = {
  title: "Вход — TeacherFlow",
};

export default function LoginPage() {
  return (
    <main className="flex min-h-screen items-center justify-center px-6 py-16">
      <div className="flex w-full max-w-md flex-col items-center gap-8">
        <SiteLogo priority />
        <AuthForm mode="login" />
      </div>
    </main>
  );
}
