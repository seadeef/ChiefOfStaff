import type { Task } from "@/api/types";

import { TaskCard } from "./TaskCard";

export function ReviewQueue({ tasks }: { tasks: Task[] }): JSX.Element {
  return (
    <section>
      <h2 className="section-heading">awaiting review ({tasks.length})</h2>
      {tasks.length === 0 ? (
        <div className="card text-sm text-ink-500">Queue is clear.</div>
      ) : (
        <div className="space-y-3">
          {tasks.map((t) => (
            <TaskCard key={t.id} task={t} />
          ))}
        </div>
      )}
    </section>
  );
}
