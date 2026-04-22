import { formatDistanceToNow } from "date-fns";

import type { PendingAction, Task } from "@/api/types";

export function AutoRunningBanner({
  tasks,
  actions,
}: {
  tasks: Task[];
  actions: PendingAction[];
}): JSX.Element | null {
  if (tasks.length === 0 && actions.length === 0) return null;

  return (
    <section className="rounded border border-emerald-400/30 bg-emerald-500/[0.04] p-4">
      <div className="flex items-center gap-2 mb-3">
        <span className="relative flex h-2 w-2">
          <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-60" />
          <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-300" />
        </span>
        <h2 className="text-2xs font-mono uppercase tracking-[0.2em] text-emerald-300">
          auto-running now ({tasks.length} task{tasks.length === 1 ? "" : "s"})
        </h2>
      </div>
      <ul className="space-y-1.5">
        {tasks.map((t) => (
          <li key={t.id} className="flex items-center gap-3 text-sm">
            <span className="chip-autonomous">auto</span>
            <span className="text-ink-100">{t.title}</span>
            <span className="text-ink-500 text-2xs font-mono ml-auto">
              {formatDistanceToNow(new Date(t.updated_at), { addSuffix: true })}
            </span>
          </li>
        ))}
        {actions.slice(0, 5).map((a) => (
          <li key={a.id} className="text-2xs font-mono text-emerald-200/80">
            • {a.tool_name} fired
            {a.resolved_at
              ? ` · ${formatDistanceToNow(new Date(a.resolved_at), { addSuffix: true })}`
              : ""}
          </li>
        ))}
      </ul>
    </section>
  );
}
