import { fetchEventSource } from "@microsoft/fetch-event-source";
import { useState } from "react";

import { API_BASE, API_KEY } from "@/api/client";
import type { SkillProposalPayload } from "@/api/types";

import { ChatComposer } from "./ChatComposer";
import { ChatMessage, type ChatMsg } from "./ChatMessage";
import { SkillProposalModal } from "./SkillProposalModal";

export function ChatPane(): JSX.Element {
  const [msgs, setMsgs] = useState<ChatMsg[]>([]);
  const [proposal, setProposal] = useState<SkillProposalPayload | null>(null);
  const [busy, setBusy] = useState(false);

  const send = async (text: string) => {
    setBusy(true);
    const history = msgs
      .filter((m) => m.role !== "tool")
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
    <div className="flex h-full min-h-[500px] flex-col gap-3">
      <div className="flex-1 overflow-y-auto flex flex-col gap-2 rounded border border-ink-800 bg-ink-950/60 p-3">
        {msgs.length === 0 ? (
          <div className="m-auto text-sm text-ink-500">
            Ask a question, delegate a task, or describe a new skill.
          </div>
        ) : (
          msgs.map((m, i) => <ChatMessage key={i} msg={m} />)
        )}
      </div>
      <ChatComposer onSend={send} disabled={busy} />
      <SkillProposalModal proposal={proposal} onClose={() => setProposal(null)} />
    </div>
  );
}
