"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ApiError, auth, setToken } from "@/lib/api-client";

interface AuthFormProps {
  mode: "login" | "signup";
}

const COPY = {
  login: {
    title: "Вход",
    description: "Введите email и пароль для доступа к рабочему столу.",
    submit: "Войти",
    altText: "Нет аккаунта?",
    altLink: "/register",
    altLabel: "Зарегистрироваться",
  },
  signup: {
    title: "Регистрация",
    description: "Создайте аккаунт учителя — займёт несколько секунд.",
    submit: "Создать аккаунт",
    altText: "Уже есть аккаунт?",
    altLink: "/login",
    altLabel: "Войти",
  },
} as const;

export function AuthForm({ mode }: AuthFormProps) {
  const router = useRouter();
  const copy = COPY[mode];
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [submitting, setSubmitting] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const fn = mode === "login" ? auth.login : auth.signup;
      const res = await fn(email, password);
      setToken(res.access_token);
      router.push("/dashboard");
    } catch (err) {
      if (err instanceof ApiError) {
        setError(humanizeError(mode, err));
      } else {
        setError("Не удалось связаться с сервером. Проверьте подключение.");
      }
      setSubmitting(false);
    }
  };

  return (
    <Card className="w-full max-w-md">
      <CardHeader>
        <CardTitle>{copy.title}</CardTitle>
        <CardDescription>{copy.description}</CardDescription>
      </CardHeader>
      <form onSubmit={onSubmit}>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="email">Email</Label>
            <Input
              id="email"
              type="email"
              required
              autoComplete={mode === "login" ? "email" : "username"}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              disabled={submitting}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="password">Пароль</Label>
            <Input
              id="password"
              type="password"
              required
              {...(mode === "signup" ? { minLength: 8 } : {})}
              autoComplete={
                mode === "login" ? "current-password" : "new-password"
              }
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              disabled={submitting}
            />
            {mode === "signup" && (
              <p className="text-xs text-muted-foreground">
                Минимум 8 символов.
              </p>
            )}
          </div>
          {error && (
            <p
              role="alert"
              className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive"
            >
              {error}
            </p>
          )}
        </CardContent>
        <CardFooter className="flex flex-col gap-3">
          <Button type="submit" className="w-full" disabled={submitting}>
            {submitting ? "Подождите…" : copy.submit}
          </Button>
          <p className="text-sm text-muted-foreground">
            {copy.altText}{" "}
            <Link
              href={copy.altLink}
              className="font-medium text-foreground underline-offset-4 hover:underline"
            >
              {copy.altLabel}
            </Link>
          </p>
        </CardFooter>
      </form>
    </Card>
  );
}

function humanizeError(mode: "login" | "signup", err: ApiError): string {
  if (err.status === 401) return "Неверный email или пароль.";
  if (err.status === 409) return "Этот email уже зарегистрирован.";
  if (err.status === 422) return "Проверьте формат email и длину пароля.";
  return mode === "login"
    ? "Не удалось войти. Попробуйте ещё раз."
    : "Не удалось создать аккаунт. Попробуйте ещё раз.";
}
