import { toast } from "sonner";

import type { Task } from "@/api/types";
import { CloseIcon, PlayGlyphIcon } from "@/components/icons";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import { useTaskMutations } from "@/hooks/useTasks";

const TERMINAL: Task["state"][] = ["DONE", "CANCELLED", "FAILED"];

export function TaskActions({ task }: { task: Task }): JSX.Element | null {
  const { cancel, runNow } = useTaskMutations();
  const isTerminal = TERMINAL.includes(task.state);
  if (isTerminal) return null;

  return (
    <div className="flex flex-wrap items-center justify-end gap-2">
      <Button
        variant="outline"
        size="sm"
        disabled={runNow.isPending}
        onClick={() =>
          runNow.mutate(task.id, {
            onSuccess: () => toast.success("Task queued to run"),
            onError: (e) => toast.error(`Run failed: ${e}`),
          })
        }
      >
        {runNow.isPending ? (
          <Spinner data-icon="inline-start" />
        ) : (
          <PlayGlyphIcon data-icon="inline-start" />
        )}
        Run now
      </Button>
      <Button
        variant="destructive"
        size="sm"
        disabled={cancel.isPending}
        onClick={() =>
          cancel.mutate(task.id, {
            onSuccess: () => toast.success("Task cancelled"),
            onError: (e) => toast.error(`Cancel failed: ${e}`),
          })
        }
      >
        <CloseIcon data-icon="inline-start" />
        Cancel
      </Button>
    </div>
  );
}
