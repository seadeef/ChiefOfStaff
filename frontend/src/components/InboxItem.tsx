import clsx from "clsx";
import { formatDistanceToNow } from "date-fns";

import type { IngestedMessage } from "@/api/types";

export function InboxItem({
  message,
  active,
  onSelect,
}: {
  message: IngestedMessage;
  active?: boolean;
  onSelect: () => void;
}): JSX.Element {
  return (
    <button
      type="button"
      onClick={onSelect}
      className={clsx(
        "w-full rounded border px-3 py-2 text-left transition-colors",
        active
          ? "border-amber-400/40 bg-amber-400/5"
          : "border-ink-800 bg-ink-900/30 hover:border-ink-600",
      )}
    >
      <div className="flex items-center gap-2 text-2xs font-mono uppercase tracking-wider">
        <span className="text-ink-500">{message.source}</span>
        <span className="text-ink-600">·</span>
        <span
          className={clsx(
            message.triage_state === "task_created"
              ? "text-emerald-300"
              : message.triage_state === "pending"
                ? "text-amber-300"
                : "text-ink-500",
          )}
        >
          {message.triage_state}
        </span>
        <span className="ml-auto text-ink-500">
          {message.received_at
            ? formatDistanceToNow(new Date(message.received_at), { addSuffix: true })
            : "—"}
        </span>
      </div>
      <div className="mt-1 text-sm text-ink-100">
        {message.subject || "(no subject)"}
      </div>
      <div className="text-2xs text-ink-400">
        from {message.sender_display || message.sender || "(unknown)"}
      </div>
    </button>
  );
}
