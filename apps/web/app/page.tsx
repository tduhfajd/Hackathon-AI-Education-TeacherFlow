export default function HomePage() {
  return (
    <main className="container mx-auto max-w-2xl px-6 py-16">
      <h1 className="text-3xl font-bold tracking-tight">TeacherFlow</h1>
      <p className="mt-4 text-muted-foreground">
        ИИ-генератор N вариантов одного учебного задания. День 1 — скелет.
      </p>
      <div className="mt-8 rounded-lg border bg-muted/30 p-4 text-sm">
        <p className="font-medium">Маршруты:</p>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-muted-foreground">
          <li>
            <code>/login</code>, <code>/register</code> — auth (PR Day 4)
          </li>
          <li>
            <code>/dashboard</code>, <code>/tasks/[id]</code>,{" "}
            <code>/library</code> — рабочий стол учителя (PR Day 4–7)
          </li>
          <li>
            <code>/share/[slug]</code> — публичная ссылка (PR Day 7)
          </li>
        </ul>
      </div>
    </main>
  );
}
