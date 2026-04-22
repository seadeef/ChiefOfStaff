import { useState } from "react";

import { InboxItem } from "@/components/InboxItem";
import { useInbox, useInboxMessage } from "@/hooks/useInbox";

export function InboxPage(): JSX.Element {
  const { data, isLoading } = useInbox();
  const [selected, setSelected] = useState<string | null>(null);
  const { data: detail } = useInboxMessage(selected);

  return (
    <div className="grid grid-cols-[320px_1fr] gap-5 h-[calc(100vh-6rem)]">
      <section className="overflow-y-auto">
        <h1 className="text-xl font-semibold text-ink-100 mb-3">Inbox</h1>
        {isLoading ? (
          <div className="text-sm text-ink-500">loading…</div>
        ) : (
          <div className="space-y-1.5">
            {data?.items.map((m) => (
              <InboxItem
                key={m.id}
                message={m}
                active={selected === m.id}
                onSelect={() => setSelected(m.id)}
              />
            ))}
          </div>
        )}
      </section>
      <section className="overflow-y-auto">
        {detail ? (
          <>
            <header className="mb-3">
              <div className="text-2xs font-mono uppercase tracking-[0.2em] text-ink-500">
                {detail.source} · {detail.triage_state}
              </div>
              <h2 className="text-lg font-medium text-ink-100 mt-1">
                {detail.subject || "(no subject)"}
              </h2>
              <div className="text-sm text-ink-400">
                from {detail.sender_display || detail.sender || "(unknown)"}
              </div>
            </header>
            <pre className="source-block">{detail.body_text || "(empty)"}</pre>
          </>
        ) : (
          <div className="m-auto text-sm text-ink-500">Select a message.</div>
        )}
      </section>
    </div>
  );
}
