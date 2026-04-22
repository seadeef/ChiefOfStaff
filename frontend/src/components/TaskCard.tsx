import { useState } from "react";

import type { PendingAction, Task } from "@/api/types";
import { useAwaitingActions } from "@/hooks/useActions";

import { AISummary } from "./AISummary";
import { ApprovalModal } from "./ApprovalModal";
import { ChipAutonomous } from "./ChipAutonomous";
import { ContextPrompt } from "./ContextPrompt";
import { SourceBlock } from "./SourceBlock";
import { StateBadge } from "./StateBadge";
import { TaskActions } from "./TaskActions";

export function TaskCard({ task }: { task: Task }): JSX.Element {
  const { data: awaiting } = useAwaitingActions();
  const [modalAction, setModalAction] = useState<PendingAction | null>(null);

  const blockers = awaiting?.items.filter((a) => a.task_id === task.id) ?? [];

  return (
    <article className="card space-y-3">
      <header className="flex flex-wrap items-center gap-2">
        <StateBadge state={task.state} />
        <ChipAutonomous auto={task.auto_execute} />
        {task.skill_name ? (
          <span className="pill border-ink-500/60 text-ink-300">skill · {task.skill_name}</span>
        ) : null}
        {task.priority >= 4 ? (
          <span className="pill border-rose-500/60 text-rose-300">p{task.priority}</span>
        ) : null}
        <div className="ml-auto text-2xs font-mono text-ink-500">
          {new Date(task.updated_at).toLocaleString()}
        </div>
      </header>

      <AISummary task={task} />

      {task.source_message_id ? <SourceBlock messageId={task.source_message_id} /> : null}

      <ContextPrompt task={task} />

      {blockers.length > 0 ? (
        <div className="rounded-sm border border-amber-500/40 bg-amber-500/5 p-3">
          <div className="mb-2 text-2xs font-mono uppercase tracking-[0.2em] text-amber-300">
            blocked on {blockers.length} action{blockers.length > 1 ? "s" : ""}
          </div>
          <div className="space-y-1">
            {blockers.map((b) => (
              <button
                key={b.id}
                type="button"
                className="block w-full rounded border border-ink-700 bg-ink-900/60 p-2 text-left text-sm hover:border-amber-400/50"
                onClick={() => setModalAction(b)}
              >
                <span className="font-mono text-ink-300">{b.tool_name}</span>
                <span className="text-ink-500"> → </span>
                <span className="text-ink-100">
                  {b.preview_text?.split("\n")[0] ?? "review action"}
                </span>
              </button>
            ))}
          </div>
        </div>
      ) : null}

      <footer>
        <TaskActions task={task} />
      </footer>

      <ApprovalModal action={modalAction} onClose={() => setModalAction(null)} />
    </article>
  );
}
