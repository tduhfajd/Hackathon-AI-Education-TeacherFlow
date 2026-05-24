import { FaqAnswer } from "@/components/zakazchik/faq-answer";

type FaqItemProps = {
  id: string;
  question: string;
  answer: string;
};

/** One Q&A block with anchor for TOC and search deep links. */
export function FaqItem({ id, question, answer }: FaqItemProps) {
  return (
    <section id={id} className="scroll-mt-24 border-b border-border pb-8 last:border-0">
      <h3 className="text-lg font-semibold tracking-tight text-foreground">
        {question}
      </h3>
      <div className="mt-3 space-y-3 text-base leading-relaxed text-muted-foreground">
        <FaqAnswer answer={answer} />
      </div>
    </section>
  );
}
