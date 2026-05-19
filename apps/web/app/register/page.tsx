import { AuthForm } from "@/components/auth/auth-form";

export const metadata = {
  title: "Регистрация — TeacherFlow",
};

export default function RegisterPage() {
  return (
    <main className="flex min-h-screen items-center justify-center px-6 py-16">
      <AuthForm mode="signup" />
    </main>
  );
}
