import { cn } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import {
  AlertGlyphIcon,
  BlockedIcon,
  CancelCircleGlyphIcon,
  CheckCircleIcon,
  ClockIcon,
  HourglassRunningIcon,
  InfoIcon,
  PlayGlyphIcon,
} from "@/components/icons";
import type { TaskState } from "@/api/types";

type StateMeta = {
  label: string;
  tone: string;
  Icon: React.ComponentType<{ className?: string }>;
};

const META: Record<TaskState, StateMeta> = {
  PENDING: {
    label: "pending",
    tone: "border-transparent bg-muted text-muted-foreground",
    Icon: InfoIcon,
  },
  SCHEDULED: {
    label: "scheduled",
    tone: "border-transparent bg-sky-500/15 text-sky-200",
    Icon: ClockIcon,
  },
  HUMAN_INPUT_REQUIRED: {
    label: "needs input",
    tone: "border-primary/40 bg-primary/10 text-primary border-dashed",
    Icon: AlertGlyphIcon,
  },
  READY: {
    label: "ready",
    tone: "border-transparent bg-cyan-500/15 text-cyan-200",
    Icon: PlayGlyphIcon,
  },
  RUNNING: {
    label: "running",
    tone: "border-transparent bg-violet-500/15 text-violet-200",
    Icon: HourglassRunningIcon,
  },
  BLOCKED: {
    label: "blocked",
    tone: "border-transparent bg-primary/10 text-primary",
    Icon: BlockedIcon,
  },
  MONITORING: {
    label: "monitoring",
    tone: "border-transparent bg-teal-500/15 text-teal-200",
    Icon: ClockIcon,
  },
  DONE: {
    label: "done",
    tone: "border-transparent bg-emerald-500/15 text-emerald-200",
    Icon: CheckCircleIcon,
  },
  FAILED: {
    label: "failed",
    tone: "border-transparent bg-destructive/10 text-destructive",
    Icon: CancelCircleGlyphIcon,
  },
  CANCELLED: {
    label: "cancelled",
    tone: "border-transparent bg-muted/70 text-muted-foreground",
    Icon: CancelCircleGlyphIcon,
  },
};

export function StateBadge({ state }: { state: TaskState }): JSX.Element {
  const { label, tone, Icon } = META[state];
  return (
    <Badge
      variant="secondary"
      className={cn(
        "font-mono text-[0.625rem] uppercase tracking-[0.12em]",
        tone,
      )}
    >
      <Icon data-icon="inline-start" />
      {label}
    </Badge>
  );
}
