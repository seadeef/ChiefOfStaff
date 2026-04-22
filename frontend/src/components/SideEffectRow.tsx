import { formatDistanceToNow } from "date-fns";

import type { SideEffect } from "@/api/types";
import { useUndoSideEffect } from "@/hooks/useSideEffects";

export function SideEffectRow({ effect }: { effect: SideEffect }): JSX.Element {
  const undoMut = useUndoSideEffect();

  return (
    <tr className="border-t border-ink-800">
      <td className="py-2 pr-3 font-mono text-2xs uppercase tracking-wider text-ink-300">
        {effect.kind}
      </td>
      <td className="py-2 pr-3 text-sm text-ink-100">{effect.summary || "—"}</td>
      <td className="py-2 pr-3 font-mono text-2xs text-ink-500">
        {effect.task_id ? effect.task_id.slice(0, 10) : "—"}
      </td>
      <td className="py-2 pr-3 font-mono text-2xs text-ink-500">
        {formatDistanceToNow(new Date(effect.occurred_at), { addSuffix: true })}
      </td>
      <td className="py-2 text-right">
        {effect.reversible && !effect.undone_at ? (
          <button
            type="button"
            className="btn"
            disabled={undoMut.isPending}
            onClick={() => undoMut.mutate(effect.id)}
          >
            Undo
          </button>
        ) : effect.undone_at ? (
          <span className="text-2xs font-mono text-ink-500">undone</span>
        ) : (
          <span className="text-2xs font-mono text-ink-600">—</span>
        )}
      </td>
    </tr>
  );
}
