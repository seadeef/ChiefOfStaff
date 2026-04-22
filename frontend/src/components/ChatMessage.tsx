import clsx from "clsx";

export interface ChatMsg {
  role: "user" | "assistant" | "tool";
  text: string;
}

export function ChatMessage({ msg }: { msg: ChatMsg }): JSX.Element {
  return (
    <div
      className={clsx(
        "rounded border px-3 py-2 text-sm whitespace-pre-wrap",
        msg.role === "user"
          ? "self-end border-amber-400/30 bg-amber-400/5 text-ink-100"
          : msg.role === "tool"
            ? "border-cyan-500/30 bg-cyan-500/5 text-cyan-200 font-mono text-2xs"
            : "border-ink-700 bg-ink-900/40 text-ink-200",
      )}
    >
      {msg.text}
    </div>
  );
}
