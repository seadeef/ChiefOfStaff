import type { Task } from "@/api/types";

export function AISummary({ task }: { task: Task }): JSX.Element {
  return (
    <div className="relative rounded-sm border border-amber-400/20 bg-amber-400/[0.03] p-3">
      <div className="absolute right-2 top-1.5 select-none text-2xs uppercase tracking-[0.2em] text-amber-400/70 font-mono">
        ai summary
      </div>
      <div className="pt-4">
        <h3 className="text-[15px] font-medium text-ink-100">{task.title}</h3>
        {task.rationale ? (
          <p className="mt-1 text-sm text-ink-300">{task.rationale}</p>
        ) : null}
      </div>
    </div>
  );
}
