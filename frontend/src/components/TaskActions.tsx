import type { Task } from "@/api/types";
import { useTaskMutations } from "@/hooks/useTasks";

export function TaskActions({ task }: { task: Task }): JSX.Element {
  const { cancel, runNow } = useTaskMutations();

  return (
    <div className="flex flex-wrap items-center gap-2">
      {task.state !== "DONE" && task.state !== "CANCELLED" && task.state !== "FAILED" ? (
        <button
          type="button"
          className="btn"
          onClick={() => runNow.mutate(task.id)}
          disabled={runNow.isPending}
        >
          Run now
        </button>
      ) : null}
      {task.state !== "CANCELLED" && task.state !== "DONE" && task.state !== "FAILED" ? (
        <button
          type="button"
          className="btn-danger"
          onClick={() => cancel.mutate(task.id)}
          disabled={cancel.isPending}
        >
          Cancel
        </button>
      ) : null}
    </div>
  );
}
