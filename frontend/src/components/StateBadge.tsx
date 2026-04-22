import clsx from "clsx";

import type { TaskState } from "@/api/types";

const STYLES: Record<TaskState, string> = {
  PENDING: "border-slate-500/60 text-slate-300 bg-slate-500/5",
  SCHEDULED: "border-cyan-500/60 text-cyan-300 bg-cyan-500/5",
  HUMAN_INPUT_REQUIRED: "border-amber-400/60 text-amber-300 border-dashed bg-amber-400/5",
  READY: "border-sky-500/60 text-sky-300 bg-sky-500/5",
  RUNNING: "border-violet-500/60 text-violet-300 bg-violet-500/5",
  BLOCKED: "border-amber-500/70 text-amber-300 bg-amber-500/10",
  MONITORING: "border-teal-500/60 text-teal-300 bg-teal-500/5",
  DONE: "border-emerald-500/60 text-emerald-300 bg-emerald-500/5",
  FAILED: "border-rose-500/60 text-rose-300 bg-rose-500/5",
  CANCELLED: "border-ink-500/60 text-ink-400 bg-ink-500/5",
};

export function StateBadge({ state }: { state: TaskState }): JSX.Element {
  return (
    <span className={clsx("pill", STYLES[state])}>
      {state === "HUMAN_INPUT_REQUIRED" ? "NEEDS INPUT" : state}
    </span>
  );
}
