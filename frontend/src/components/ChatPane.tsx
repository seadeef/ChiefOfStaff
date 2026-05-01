import { fetchEventSource } from "@microsoft/fetch-event-source";
import { useEffect, useRef, useState } from "react";

import { API_BASE, API_KEY } from "@/api/client";
import type { SkillProposalPayload } from "@/api/types";
import { ChatIcon } from "@/components/icons";
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/ui/empty";

import { ChatComposer } from "./ChatComposer";
import { ChatMessage, type ChatMsg } from "./ChatMessage";
import { SkillProposalModal } from "./SkillProposalModal";

export function ChatPane(): JSX.Element {
  const [msgs, setMsgs] = useState<ChatMsg[]>([]);
  const [proposal, setProposal] = useState<SkillProposalPayload | null>(null);
  const [busy, setBusy] = useState(false);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [msgs]);

  const send = async (text: string) => {
    setBusy(true);
    const history = msgs
      .filter((m): m is { role: "user" | "assistant"; text: string } =>
        m.role === "user" || m.role === "assistant",
      )
      .map((m) => ({ role: m.role, text: m.text }));
    setMsgs((prev) => [...prev, { role: "user", text }, { role: "assistant", text: "" }]);

    let aggregated = "";
    const controller = new AbortController();
    try {
      await fetchEventSource(`${API_BASE}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "x-api-key": API_KEY,
          Accept: "text/event-stream",
        },
        body: JSON.stringify({ text, history }),
        signal: controller.signal,
        onmessage(evt) {
          try {
            const data = JSON.parse(evt.data);
            if (evt.event === "token" && typeof data.text === "string") {
              aggregated += data.text;
              setMsgs((prev) => {
                const copy = [...prev];
                copy[copy.length - 1] = { role: "assistant", text: aggregated };
                return copy;
              });
            } else if (evt.event === "tool_use") {
              setMsgs((prev) => [
                ...prev,
                { role: "tool", text: `→ ${data.name ?? "tool_use"}` },
              ]);
            } else if (evt.event === "action") {
              const action = data.action ?? data;
              if (action?.kind === "propose_skill" && action.payload) {
                setProposal(action.payload as SkillProposalPayload);
              }
            } else if (evt.event === "done" && typeof data.text === "string") {
              aggregated = data.text;
              setMsgs((prev) => {
                const copy = [...prev];
                copy[copy.length - 1] = { role: "assistant", text: aggregated };
                return copy;
              });
            }
          } catch {
            /* noop */
          }
        },
        onerror(err) {
          throw err;
        },
      });
    } catch (e) {
      setMsgs((prev) => [...prev, { role: "tool", text: `error: ${String(e)}` }]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex min-h-0 flex-1 flex-col gap-4">
      <div className="min-h-0 flex-1 overflow-hidden rounded-2xl border border-border bg-card/30">
        <div className="h-full overflow-y-auto">
          <div className="flex min-h-full flex-col gap-3 p-5">
            {msgs.length === 0 ? (
              <Empty className="my-auto">
                <EmptyHeader>
                  <EmptyMedia variant="icon">
                    <ChatIcon />
                  </EmptyMedia>
                  <EmptyTitle>Start a conversation</EmptyTitle>
                  <EmptyDescription>
                    Ask a question, queue a task, or describe a new skill.
                  </EmptyDescription>
                </EmptyHeader>
              </Empty>
            ) : (
              msgs.map((m, i) => <ChatMessage key={i} msg={m} />)
            )}
            <div ref={bottomRef} />
          </div>
        </div>
      </div>
      <ChatComposer onSend={send} disabled={busy} />
      <SkillProposalModal proposal={proposal} onClose={() => setProposal(null)} />
    </div>
  );
}
