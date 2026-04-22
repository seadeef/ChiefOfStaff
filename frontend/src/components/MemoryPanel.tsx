import type { MemoryNote } from "@/api/types";
import { useMemoryMutations } from "@/hooks/useMemory";

export function MemoryPanel({ note }: { note: MemoryNote }): JSX.Element {
  const { patchNote, deleteNote } = useMemoryMutations();
  return (
    <article className="card">
      <header className="mb-2 flex items-center gap-2">
        {note.pinned ? (
          <span className="pill border-amber-400/60 text-amber-300">pinned</span>
        ) : null}
        <span className="pill border-ink-500/60 text-ink-400">importance {note.importance}</span>
        <h3 className="text-sm font-medium text-ink-100">{note.topic}</h3>
        <div className="ml-auto flex gap-1">
          <button
            type="button"
            className="btn"
            onClick={() =>
              patchNote.mutate({ id: note.id, patch: { pinned: !note.pinned } })
            }
          >
            {note.pinned ? "Unpin" : "Pin"}
          </button>
          <button
            type="button"
            className="btn-danger"
            onClick={() => deleteNote.mutate(note.id)}
          >
            Delete
          </button>
        </div>
      </header>
      <p className="whitespace-pre-wrap text-sm text-ink-200">{note.content}</p>
      {note.tags.length > 0 ? (
        <div className="mt-2 flex flex-wrap gap-1.5">
          {note.tags.map((t) => (
            <span key={t} className="pill border-ink-600 text-ink-400">
              {t}
            </span>
          ))}
        </div>
      ) : null}
    </article>
  );
}
