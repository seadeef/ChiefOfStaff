import { useState } from "react";

import { SideEffectRow } from "@/components/SideEffectRow";
import { useSideEffects } from "@/hooks/useSideEffects";

const KIND_OPTIONS = [
  "",
  "email_sent",
  "event_created",
  "event_updated",
  "event_deleted",
  "doc_created",
  "slack_posted",
  "imessage_sent",
  "memory_written",
  "skill_created",
];

export function SideEffectsPage(): JSX.Element {
  const [kind, setKind] = useState<string>("");
  const { data, isLoading } = useSideEffects(kind || undefined);

  return (
    <div>
      <header className="mb-5 flex items-center gap-3">
        <h1 className="text-xl font-semibold text-ink-100">Side Effects</h1>
        <select
          className="input max-w-xs"
          value={kind}
          onChange={(e) => setKind(e.target.value)}
        >
          {KIND_OPTIONS.map((k) => (
            <option key={k} value={k}>
              {k || "all kinds"}
            </option>
          ))}
        </select>
      </header>
      {isLoading ? (
        <div className="text-sm text-ink-500">loading…</div>
      ) : (
        <table className="w-full text-left">
          <thead>
            <tr className="text-2xs font-mono uppercase tracking-[0.2em] text-ink-500">
              <th className="pb-2 pr-3">kind</th>
              <th className="pb-2 pr-3">summary</th>
              <th className="pb-2 pr-3">task</th>
              <th className="pb-2 pr-3">when</th>
              <th className="pb-2 text-right">undo</th>
            </tr>
          </thead>
          <tbody>
            {data?.items.map((e) => <SideEffectRow key={e.id} effect={e} />)}
          </tbody>
        </table>
      )}
    </div>
  );
}
