import { useState } from "react";

import type { PendingAction, Task } from "@/api/types";
import { AlertGlyphIcon } from "@/components/icons";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardFooter } from "@/components/ui/card";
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
    <Card className="gap-0 overflow-hidden">
      <div className="flex flex-wrap items-center gap-2 border-b border-border/50 bg-muted/20 px-5 py-3">
        <StateBadge state={task.state} />
        <ChipAutonomous auto={task.auto_execute} />
        {task.skill_name ? (
          <Badge variant="outline" className="font-mono text-[0.6875rem]">
            skill · {task.skill_name}
          </Badge>
        ) : null}
        {task.priority >= 4 ? (
          <Badge
            variant="secondary"
            className="border-transparent bg-destructive/10 text-destructive font-mono"
          >
            p{task.priority}
          </Badge>
        ) : null}
        <div className="ml-auto font-mono text-[0.6875rem] text-muted-foreground">
          {new Date(task.updated_at).toLocaleString()}
        </div>
      </div>

      <CardContent className="flex flex-col gap-4 pt-5">
        <AISummary task={task} />
        {task.source_message_id ? <SourceBlock messageId={task.source_message_id} /> : null}
        <ContextPrompt task={task} />

        {blockers.length > 0 ? (
          <div className="rounded-lg border border-primary/30 bg-primary/5 p-3">
            <div className="mb-2 flex items-center gap-1.5 font-mono text-[0.6875rem] uppercase tracking-[0.18em] text-primary">
              <AlertGlyphIcon className="size-3" />
              blocked on {blockers.length} action{blockers.length > 1 ? "s" : ""}
            </div>
            <div className="flex flex-col gap-1.5">
              {blockers.map((b) => (
                <button
                  key={b.id}
                  type="button"
                  onClick={() => setModalAction(b)}
                  className="group w-full rounded-md border border-border bg-background/40 px-3 py-2 text-left text-sm transition-colors hover:border-primary/50 hover:bg-primary/5"
                >
                  <span className="font-mono text-[0.75rem] text-muted-foreground">
                    {b.tool_name}
                  </span>
                  <span className="mx-1.5 text-muted-foreground/60">→</span>
                  <span className="text-foreground">
                    {b.preview_text?.split("\n")[0] ?? "review action"}
                  </span>
                </button>
              ))}
            </div>
          </div>
        ) : null}
      </CardContent>

      <CardFooter className="border-t border-border/50 bg-muted/20 py-3">
        <TaskActions task={task} />
      </CardFooter>

      <ApprovalModal action={modalAction} onClose={() => setModalAction(null)} />
    </Card>
  );
}
