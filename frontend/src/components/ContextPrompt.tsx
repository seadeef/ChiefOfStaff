import { useState } from "react";

import type { Task } from "@/api/types";
import { useTaskMutations } from "@/hooks/useTasks";

export function ContextPrompt({ task }: { task: Task }): JSX.Element | null {
  const { provideContext } = useTaskMutations();
  const [answers, setAnswers] = useState<Record<string, string>>({});

  if (!task.needs_context || task.needs_context.length === 0) return null;

  return (
    <div className="rounded-sm border border-amber-400/30 bg-amber-400/[0.04] p-3">
      <div className="mb-2 text-2xs font-mono uppercase tracking-[0.2em] text-amber-300/80">
        kevin needs to answer
      </div>
      <div className="space-y-2">
        {task.needs_context.map((q) => (
          <label key={q} className="block">
            <span className="block text-sm text-ink-200 mb-1">{q}</span>
            <input
              className="input"
              value={answers[q] ?? task.context_answers[q] ?? ""}
              onChange={(e) => setAnswers({ ...answers, [q]: e.target.value })}
            />
          </label>
        ))}
      </div>
      <div className="mt-3 flex justify-end">
        <button
          type="button"
          className="btn-accent"
          disabled={provideContext.isPending}
          onClick={() =>
            provideContext.mutate({
              id: task.id,
              answers: { ...task.context_answers, ...answers },
            })
          }
        >
          Submit answers
        </button>
      </div>
    </div>
  );
}
