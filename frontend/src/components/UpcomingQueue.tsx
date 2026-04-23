import { format } from "date-fns";

import type { Task } from "@/api/types";
import { SectionHeading } from "@/components/RecentList";
import { CalendarIcon, ClockIcon } from "@/components/icons";
import { Badge } from "@/components/ui/badge";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";

import { ChipAutonomous } from "./ChipAutonomous";
import { StateBadge } from "./StateBadge";

export function UpcomingQueue({ tasks }: { tasks: Task[] }): JSX.Element {
  return (
    <section>
      <SectionHeading count={tasks.length}>upcoming &amp; scheduled</SectionHeading>
      {tasks.length === 0 ? (
        <Empty className="rounded-xl border border-dashed border-border">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <CalendarIcon />
            </EmptyMedia>
            <EmptyTitle>Nothing scheduled</EmptyTitle>
            <EmptyDescription>Future work will show up here.</EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : (
        <ul className="flex flex-col gap-2">
          {tasks.map((t) => (
            <li
              key={t.id}
              className="flex flex-wrap items-center gap-3 rounded-lg border border-border bg-card/40 px-4 py-2.5 text-sm transition-colors hover:bg-card/70"
            >
              <ClockIcon className="size-4 text-cyan-300" />
              <StateBadge state={t.state} />
              <ChipAutonomous auto={t.auto_execute} />
              <span className="text-foreground">{t.title}</span>
              {t.skill_name ? (
                <Badge variant="outline" className="font-mono text-[0.6875rem]">
                  {t.skill_name}
                </Badge>
              ) : null}
              <span className="ml-auto font-mono text-[0.6875rem] text-muted-foreground">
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
