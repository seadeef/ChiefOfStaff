import type { Workflow } from "@/api/types";

export function WorkflowCard({ workflow }: { workflow: Workflow }): JSX.Element {
  return (
    <article className="card">
      <header className="mb-1 flex items-center gap-2">
        <h3 className="text-sm font-medium text-ink-100">{workflow.name}</h3>
        <span className="pill border-emerald-500/60 text-emerald-300">
          {workflow.success_count}✓
        </span>
        <span className="pill border-rose-500/60 text-rose-300">
          {workflow.failure_count}✗
        </span>
      </header>
      {workflow.description ? (
        <p className="mt-1 text-sm text-ink-300">{workflow.description}</p>
      ) : null}
      {workflow.trigger_hints.length > 0 ? (
        <div className="mt-2 flex flex-wrap gap-1.5">
          {workflow.trigger_hints.map((t) => (
            <span key={t} className="pill border-ink-600 text-ink-400">
              {t}
            </span>
          ))}
        </div>
      ) : null}
    </article>
  );
}
