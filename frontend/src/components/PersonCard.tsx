import type { Person } from "@/api/types";

export function PersonCard({ person }: { person: Person }): JSX.Element {
  return (
    <article className="card">
      <header className="mb-1 flex items-center gap-2">
        <h3 className="text-sm font-medium text-ink-100">
          {person.display_name || person.canonical_email}
        </h3>
        <span className="pill border-ink-500/60 text-ink-400">imp {person.importance}</span>
      </header>
      <div className="font-mono text-2xs text-ink-400">{person.canonical_email}</div>
      {person.role || person.org ? (
        <div className="mt-1 text-sm text-ink-300">
          {[person.role, person.org].filter(Boolean).join(" · ")}
        </div>
      ) : null}
      {person.notes ? (
        <p className="mt-2 text-sm text-ink-300 whitespace-pre-wrap">{person.notes}</p>
      ) : null}
    </article>
  );
}
