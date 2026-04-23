import { cn } from "@/lib/utils";

export interface ChatMsg {
  role: "user" | "assistant" | "tool";
  text: string;
}

export function ChatMessage({ msg }: { msg: ChatMsg }): JSX.Element {
  if (msg.role === "tool") {
    return (
      <div className="self-start rounded-md bg-muted/40 px-3 py-1.5 font-mono text-[0.75rem] text-muted-foreground">
        <span className="text-foreground/60">{msg.text}</span>
      </div>
    );
  }

  const isUser = msg.role === "user";

  return (
    <div
      className={cn(
        "max-w-[80%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed whitespace-pre-wrap shadow-sm",
        isUser
          ? "self-end rounded-br-sm bg-primary text-primary-foreground"
          : "self-start rounded-bl-sm border border-border bg-card text-foreground",
      )}
    >
      {msg.text || (isUser ? "" : <span className="text-muted-foreground">…</span>)}
    </div>
  );
}
