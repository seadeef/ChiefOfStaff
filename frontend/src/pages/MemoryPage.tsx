import clsx from "clsx";
import { useState } from "react";

import { MemoryPanel } from "@/components/MemoryPanel";
import { PersonCard } from "@/components/PersonCard";
import { WorkflowCard } from "@/components/WorkflowCard";
import { useMemoryNotes, usePeople, useWorkflows } from "@/hooks/useMemory";

type Tab = "notes" | "people" | "workflows";

export function MemoryPage(): JSX.Element {
  const [tab, setTab] = useState<Tab>("notes");
  const notes = useMemoryNotes();
  const people = usePeople();
  const workflows = useWorkflows();

  return (
    <div>
      <header className="mb-5 flex items-center gap-2">
        <h1 className="text-xl font-semibold text-ink-100">Memory</h1>
      </header>
      <div className="mb-4 flex gap-1">
        {(["notes", "people", "workflows"] as Tab[]).map((t) => (
          <button
            key={t}
            type="button"
            className={clsx(
              "rounded px-3 py-1 text-sm uppercase tracking-wider font-mono",
              tab === t
                ? "bg-amber-400/10 text-amber-200 border border-amber-400/40"
                : "text-ink-400 hover:text-ink-200 border border-transparent",
            )}
            onClick={() => setTab(t)}
          >
            {t}
          </button>
        ))}
      </div>

      {tab === "notes" && (
        <div className="space-y-3">
          {notes.data?.items.map((n) => <MemoryPanel key={n.id} note={n} />)}
          {notes.data?.items.length === 0 ? (
            <div className="card text-sm text-ink-500">no notes yet.</div>
          ) : null}
        </div>
      )}
      {tab === "people" && (
        <div className="grid grid-cols-2 gap-3">
          {people.data?.items.map((p) => <PersonCard key={p.id} person={p} />)}
        </div>
      )}
      {tab === "workflows" && (
        <div className="grid grid-cols-2 gap-3">
          {workflows.data?.items.map((w) => <WorkflowCard key={w.id} workflow={w} />)}
        </div>
      )}
    </div>
  );
}
