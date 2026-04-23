import { SparklesIcon } from "@hugeicons/core-free-icons";
import { HugeiconsIcon } from "@hugeicons/react";

import type { Task } from "@/api/types";

export function AISummary({ task }: { task: Task }): JSX.Element {
  return (
    <div className="relative rounded-lg border border-primary/20 bg-gradient-to-br from-primary/[0.08] via-primary/[0.03] to-transparent p-4">
      <div className="flex items-center gap-2">
        <HugeiconsIcon
          icon={SparklesIcon}
          className="size-3.5 text-primary"
          strokeWidth={2}
        />
        <span className="font-mono text-[0.625rem] uppercase tracking-[0.2em] text-primary">
          ai summary
        </span>
      </div>
      <h3 className="mt-2 text-[15px] font-medium leading-snug text-foreground">
        {task.title}
      </h3>
      {task.rationale ? (
        <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">
          {task.rationale}
        </p>
      ) : null}
    </div>
  );
}
