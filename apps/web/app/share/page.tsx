import { ShareStudentChrome } from "@/components/share/share-student-chrome";

export default function ShareIndexPage() {
  return (
    <ShareStudentChrome
      title="Откройте ссылку от учителя"
      description={
        <>
          <p>
            На этой странице нет задания — нужна персональная ссылка, которую
            учитель отправил вам в чате или на почте. Она выглядит примерно так:{" "}
            <span className="font-mono text-xs text-foreground">
              …/share/abc123xyz
            </span>
          </p>
          <ul className="mt-4 list-inside list-disc space-y-1">
            <li>
              В ссылке есть код после слова share — без него страница не откроется
            </li>
            <li>Ответы и эталон в ссылке не показываются</li>
            <li>Можно скачать PDF или DOCX для работы офлайн</li>
          </ul>
        </>
      }
    />
  );
}
