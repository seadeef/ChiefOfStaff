import { formatDistanceToNow } from "date-fns";

import type { IngestedMessage } from "@/api/types";
import { cn } from "@/lib/utils";

const TRIAGE_TONE: Record<string, string> = {
  task_created: "text-emerald-300",
  pending: "text-primary",
};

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
      className={cn(
        "group w-full rounded-lg border px-3.5 py-3 text-left transition-all",
        active
          ? "border-primary/40 bg-primary/[0.06] shadow-sm"
          : "border-border/60 bg-card/30 hover:border-border hover:bg-card/70",
      )}
    >
      <div className="flex items-center gap-2 font-mono text-[0.625rem] uppercase tracking-[0.18em]">
        <span className="text-muted-foreground">{message.source}</span>
        <span className="text-muted-foreground/50">·</span>
        <span className={cn(TRIAGE_TONE[message.triage_state] ?? "text-muted-foreground")}>
          {message.triage_state}
        </span>
        <span className="ml-auto text-muted-foreground">
          {message.received_at
            ? formatDistanceToNow(new Date(message.received_at), { addSuffix: true })
            : "—"}
        </span>
      </div>
      <div className="mt-1.5 truncate text-sm font-medium text-foreground">
        {message.subject || "(no subject)"}
      </div>
      <div className="mt-0.5 truncate text-xs text-muted-foreground">
        from {message.sender_display || message.sender || "(unknown)"}
      </div>
    </button>
  );
}
