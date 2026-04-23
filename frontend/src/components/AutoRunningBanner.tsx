import { formatDistanceToNow } from "date-fns";

import type { PendingAction, Task } from "@/api/types";
import { ZapChargeIcon } from "@/components/icons";
import { Badge } from "@/components/ui/badge";

export function AutoRunningBanner({
  tasks,
  actions,
}: {
  tasks: Task[];
  actions: PendingAction[];
}): JSX.Element | null {
  if (tasks.length === 0 && actions.length === 0) return null;

  return (
    <section className="relative overflow-hidden rounded-xl border border-emerald-400/20 bg-gradient-to-br from-emerald-500/10 via-emerald-500/5 to-transparent p-5">
      <div className="pointer-events-none absolute -right-16 -top-16 size-48 rounded-full bg-emerald-400/10 blur-3xl" />
      <header className="mb-3 flex items-center gap-2.5">
        <span className="relative flex size-2">
          <span className="absolute inline-flex size-full animate-ping rounded-full bg-emerald-400 opacity-60" />
          <span className="relative inline-flex size-2 rounded-full bg-emerald-300" />
        </span>
        <h2 className="font-mono text-[0.6875rem] uppercase tracking-[0.18em] text-emerald-300">
          auto-running now · {tasks.length} task{tasks.length === 1 ? "" : "s"}
        </h2>
      </header>
      <ul className="flex flex-col gap-2">
        {tasks.map((t) => (
          <li key={t.id} className="flex items-center gap-3 text-sm">
            <Badge
              variant="secondary"
              className="border-transparent bg-emerald-500/20 text-emerald-100"
            >
              <ZapChargeIcon data-icon="inline-start" />
              auto
            </Badge>
            <span className="flex-1 truncate text-foreground">{t.title}</span>
            <span className="shrink-0 font-mono text-[0.6875rem] text-muted-foreground">
              {formatDistanceToNow(new Date(t.updated_at), { addSuffix: true })}
            </span>
          </li>
        ))}
        {actions.slice(0, 5).map((a) => (
          <li
            key={a.id}
            className="flex items-center gap-2 pl-1 font-mono text-[0.75rem] text-emerald-200/80"
          >
            <span className="text-emerald-400/70">↳</span>
            {a.tool_name} fired
            {a.resolved_at
              ? ` · ${formatDistanceToNow(new Date(a.resolved_at), { addSuffix: true })}`
              : ""}
          </li>
        ))}
      </ul>
    </section>
  );
}
