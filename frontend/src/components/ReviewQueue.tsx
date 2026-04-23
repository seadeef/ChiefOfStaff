import type { Task } from "@/api/types";
import { SectionHeading } from "@/components/RecentList";
import { CheckCircleIcon } from "@/components/icons";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";

import { TaskCard } from "./TaskCard";

export function ReviewQueue({ tasks }: { tasks: Task[] }): JSX.Element {
  return (
    <section>
      <SectionHeading count={tasks.length}>awaiting review</SectionHeading>
      {tasks.length === 0 ? (
        <Empty className="rounded-xl border border-dashed border-border">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <CheckCircleIcon />
            </EmptyMedia>
            <EmptyTitle>Queue is clear</EmptyTitle>
            <EmptyDescription>
              No tasks waiting on your review right now.
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : (
        <div className="flex flex-col gap-4">
          {tasks.map((t) => (
            <TaskCard key={t.id} task={t} />
          ))}
        </div>
      )}
    </section>
  );
}
