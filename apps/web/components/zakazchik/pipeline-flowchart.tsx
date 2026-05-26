import { cn } from "@/lib/utils";

const PIPELINE_MARKER = "[[pipeline-flowchart]]";

export function isPipelineFlowchartMarker(block: string): boolean {
  return block.trim() === PIPELINE_MARKER;
}

type NodeKind = "start" | "step" | "decision" | "branch" | "end";

type FlowNode = {
  id: string;
  label: string;
  kind: NodeKind;
  hint?: string;
};

const NODES: FlowNode[] = [
  { id: "a", label: "Эталон + ответ учителя", kind: "start" },
  { id: "b", label: "1. Анализатор", kind: "step" },
  { id: "c", label: "2. Генератор", kind: "step" },
  {
    id: "d",
    label: "Простая математика с числами?",
    kind: "decision",
  },
  {
    id: "e",
    label: "Шаблон без LLM",
    kind: "branch",
    hint: "детерминированная подстановка чисел",
  },
  { id: "f", label: "GigaChat Pro", kind: "branch", hint: "генерация через модель" },
  { id: "g", label: "Черновик N вариантов", kind: "step" },
  { id: "h", label: "3. Дешёвые проверки", kind: "step", hint: "ответы, похожесть, инварианты" },
  { id: "i", label: "4. Три судьи", kind: "step" },
  { id: "j", label: "5. Голосование + пороги YAML", kind: "step" },
  { id: "k", label: "Есть брак?", kind: "decision" },
  {
    id: "l",
    label: "6. Починка только плохих",
    kind: "step",
    hint: "до 4 попыток на комплект",
  },
  { id: "m", label: "Сохранить в БД", kind: "end" },
];

function Arrow({ className }: { className?: string }) {
  return (
    <div
      className={cn("flex justify-center py-1 text-muted-foreground", className)}
      aria-hidden
    >
      <svg width="16" height="20" viewBox="0 0 16 20" fill="none">
        <path
          d="M8 0v14M8 14l-4-4M8 14l4-4"
          stroke="currentColor"
          strokeWidth="1.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </div>
  );
}

function NodeBox({ node }: { node: FlowNode }) {
  const isDecision = node.kind === "decision";
  const isStart = node.kind === "start";
  const isEnd = node.kind === "end";
  const isBranch = node.kind === "branch";

  return (
    <div className="flex flex-col items-center gap-1">
      <div
        className={cn(
          "max-w-[16rem] px-4 py-2.5 text-center text-sm font-medium leading-snug",
          isDecision &&
            "rotate-0 border border-primary/30 bg-primary/5 text-foreground sm:max-w-[14rem]",
          isDecision && "rounded-lg",
          !isDecision && "rounded-lg border border-border bg-card text-foreground",
          isStart && "border-primary/40 bg-primary/5",
          isEnd && "border-emerald-600/30 bg-emerald-50 text-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-100",
          isBranch && "max-w-[11rem] border-dashed bg-muted/30 text-sm font-normal",
        )}
      >
        {node.label}
      </div>
      {node.hint ? (
        <p className="max-w-[14rem] text-center text-xs text-muted-foreground">{node.hint}</p>
      ) : null}
    </div>
  );
}

/** Vertical pipeline diagram for zakazchik articles (customer-facing). */
export function PipelineFlowchart() {
  return (
    <figure
      className="my-6 rounded-lg border border-border bg-muted/20 p-4 sm:p-6"
      aria-label="Схема цепочки генерации вариантов"
    >
      <figcaption className="mb-4 text-sm font-medium text-foreground">
        Цепочка обработки одного комплекта вариантов
      </figcaption>

      <div className="mx-auto max-w-md">
        <NodeBox node={NODES[0]} />
        <Arrow />
        <NodeBox node={NODES[1]} />
        <Arrow />
        <NodeBox node={NODES[2]} />
        <Arrow />
        <NodeBox node={NODES[3]} />

        <div className="mt-3 grid grid-cols-2 gap-3">
          <div className="flex flex-col items-center">
            <span className="mb-1 text-xs font-medium text-muted-foreground">да</span>
            <NodeBox node={NODES[4]} />
          </div>
          <div className="flex flex-col items-center">
            <span className="mb-1 text-xs font-medium text-muted-foreground">нет</span>
            <NodeBox node={NODES[5]} />
          </div>
        </div>

        <div className="relative mt-2">
          <div className="absolute left-1/4 right-1/4 top-0 h-px bg-border" aria-hidden />
          <Arrow className="pt-2" />
        </div>

        <NodeBox node={NODES[6]} />
        <Arrow />
        <NodeBox node={NODES[7]} />
        <Arrow />
        <NodeBox node={NODES[8]} />
        <Arrow />
        <NodeBox node={NODES[9]} />
        <Arrow />
        <NodeBox node={NODES[10]} />

        <div className="mt-3 space-y-2">
          <div className="flex flex-col items-center">
            <span className="mb-1 text-xs font-medium text-muted-foreground">
              да, попыток меньше 4
            </span>
            <NodeBox node={NODES[11]} />
            <p className="mt-2 text-center text-xs text-muted-foreground">
              → снова к шагу «Три судьи»
            </p>
          </div>
          <Arrow />
          <div className="flex flex-col items-center">
            <span className="mb-1 text-xs font-medium text-muted-foreground">
              нет или лимит
            </span>
            <NodeBox node={NODES[12]} />
          </div>
        </div>
      </div>

      <p className="mt-4 text-xs leading-relaxed text-muted-foreground">
        На простых числовых задачах математики часть вариантов собирается шаблоном без вызова
        модели — это ускоряет комплект и снижает расход токенов. Смысловые проверки и пороги
        сложности действуют для обоих путей.
      </p>
    </figure>
  );
}
