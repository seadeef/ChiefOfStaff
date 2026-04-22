import { formatDistanceToNow } from "date-fns";

import type { Task } from "@/api/types";

import { StateBadge } from "./StateBadge";

export function RecentList({ tasks }: { tasks: Task[] }): JSX.Element {
  return (
    <section>
      <h2 className="section-heading">recently active ({tasks.length})</h2>
      {tasks.length === 0 ? (
        <div className="card text-sm text-ink-500">No recent activity.</div>
      ) : (
        <ul className="space-y-1">
          {tasks.map((t) => (
            <li
              key={t.id}
              className="flex items-center gap-3 rounded px-3 py-1.5 text-sm hover:bg-ink-900/40"
            >
              <StateBadge state={t.state} />
              <span className="flex-1 truncate text-ink-200">{t.title}</span>
              <span className="font-mono text-2xs text-ink-500">
                {formatDistanceToNow(new Date(t.updated_at), { addSuffix: true })}
              </span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
