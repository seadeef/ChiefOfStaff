import { format } from "date-fns";

import type { Task } from "@/api/types";

import { ChipAutonomous } from "./ChipAutonomous";
import { StateBadge } from "./StateBadge";

export function UpcomingQueue({ tasks }: { tasks: Task[] }): JSX.Element {
  return (
    <section>
      <h2 className="section-heading">upcoming / scheduled ({tasks.length})</h2>
      {tasks.length === 0 ? (
        <div className="card text-sm text-ink-500">Nothing scheduled.</div>
      ) : (
        <ul className="space-y-2">
          {tasks.map((t) => (
            <li
              key={t.id}
              className="flex flex-wrap items-center gap-3 rounded border border-ink-800 bg-ink-900/30 px-3 py-2 text-sm"
            >
              <ClockIcon />
              <StateBadge state={t.state} />
              <ChipAutonomous auto={t.auto_execute} />
              <span className="text-ink-100">{t.title}</span>
              {t.skill_name ? (
                <span className="pill border-ink-500/60 text-ink-400">{t.skill_name}</span>
              ) : null}
              <span className="ml-auto font-mono text-2xs text-ink-500">
                {t.next_run_at ? format(new Date(t.next_run_at), "MMM d · HH:mm") : "—"}
                {t.recurrence_cron ? ` · ${t.recurrence_cron}` : ""}
              </span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function ClockIcon() {
  return (
    <svg width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5" className="text-cyan-300">
      <circle cx="8" cy="8" r="6" />
      <path d="M8 4v4l2.5 1.5" />
    </svg>
  );
}
