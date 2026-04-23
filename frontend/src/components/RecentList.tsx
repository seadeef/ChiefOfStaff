import { formatDistanceToNow } from "date-fns";

import type { Task } from "@/api/types";
import { Empty, EmptyDescription, EmptyHeader, EmptyTitle } from "@/components/ui/empty";

import { StateBadge } from "./StateBadge";

export function RecentList({ tasks }: { tasks: Task[] }): JSX.Element {
  return (
    <section>
      <SectionHeading count={tasks.length}>recently active</SectionHeading>
      {tasks.length === 0 ? (
        <Empty className="rounded-xl border border-dashed border-border">
          <EmptyHeader>
            <EmptyTitle>Nothing recent</EmptyTitle>
            <EmptyDescription>Completed work will appear here.</EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : (
        <ul className="divide-y divide-border/60 rounded-xl border border-border bg-card/30">
          {tasks.map((t) => (
            <li
              key={t.id}
              className="flex items-center gap-3 px-4 py-2.5 text-sm transition-colors hover:bg-muted/40"
            >
              <StateBadge state={t.state} />
              <span className="flex-1 truncate text-foreground">{t.title}</span>
              <span className="shrink-0 font-mono text-[0.6875rem] text-muted-foreground">
                {formatDistanceToNow(new Date(t.updated_at), { addSuffix: true })}
              </span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export function SectionHeading({
  count,
  children,
}: {
  count?: number;
  children: React.ReactNode;
}): JSX.Element {
  return (
    <div className="mb-3 flex items-baseline gap-2">
      <h2 className="font-mono text-[0.6875rem] uppercase tracking-[0.2em] text-muted-foreground">
        {children}
      </h2>
      {typeof count === "number" ? (
        <span className="font-mono text-[0.6875rem] text-muted-foreground/70">
          {count}
        </span>
      ) : null}
    </div>
  );
}
