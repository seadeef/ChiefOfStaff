import { useState } from "react";
import { toast } from "sonner";

import type { Task } from "@/api/types";
import { AlertGlyphIcon, CheckIcon } from "@/components/icons";
import { Button } from "@/components/ui/button";
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { useTaskMutations } from "@/hooks/useTasks";

export function ContextPrompt({ task }: { task: Task }): JSX.Element | null {
  const { provideContext } = useTaskMutations();
  const [answers, setAnswers] = useState<Record<string, string>>({});

  if (!task.needs_context || task.needs_context.length === 0) return null;

  return (
    <div className="rounded-lg border border-primary/30 bg-gradient-to-br from-primary/[0.08] to-transparent p-4">
      <div className="mb-3 flex items-center gap-1.5 font-mono text-[0.6875rem] uppercase tracking-[0.18em] text-primary">
        <AlertGlyphIcon className="size-3" />
        kevin needs to answer
      </div>
      <FieldGroup>
        {task.needs_context.map((q, i) => (
          <Field key={q}>
            <FieldLabel htmlFor={`ctx-${task.id}-${i}`}>{q}</FieldLabel>
            <Input
              id={`ctx-${task.id}-${i}`}
              value={answers[q] ?? task.context_answers[q] ?? ""}
              onChange={(e) => setAnswers({ ...answers, [q]: e.target.value })}
            />
          </Field>
        ))}
      </FieldGroup>
      <div className="mt-4 flex justify-end">
        <Button
          size="sm"
          disabled={provideContext.isPending}
          onClick={() =>
            provideContext.mutate(
              {
                id: task.id,
                answers: { ...task.context_answers, ...answers },
              },
              {
                onSuccess: () => toast.success("Answers submitted"),
                onError: (e) => toast.error(`Submit failed: ${e}`),
              },
            )
          }
        >
          <CheckIcon data-icon="inline-start" />
          Submit answers
        </Button>
      </div>
    </div>
  );
}
