import { AuthForm } from "@/components/auth/auth-form";

export const metadata = {
  title: "Вход — TeacherFlow",
};

export default function LoginPage() {
  return (
    <main className="flex min-h-screen items-center justify-center px-6 py-16">
      <AuthForm mode="login" />
    </main>
  );
}
