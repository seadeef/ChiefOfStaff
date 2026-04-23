import { useState } from "react";

import { PlayGlyphIcon } from "@/components/icons";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

export function ChatComposer({
  onSend,
  disabled,
}: {
  onSend: (text: string) => void;
  disabled?: boolean;
}): JSX.Element {
  const [text, setText] = useState("");

  const submit = () => {
    const t = text.trim();
    if (!t) return;
    onSend(t);
    setText("");
  };

  return (
    <form
      className="relative flex w-full items-end gap-0 rounded-2xl border border-border bg-card/60 p-2 shadow-sm focus-within:border-ring focus-within:ring-2 focus-within:ring-ring/30"
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      <Textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Ask, or describe a new skill…"
        disabled={disabled}
        rows={1}
        className="min-h-0 flex-1 resize-none border-0 bg-transparent px-2 py-2 shadow-none focus-visible:ring-0 focus-visible:ring-offset-0"
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            submit();
          }
        }}
      />
      <Button
        type="submit"
        size="icon-sm"
        disabled={disabled || !text.trim()}
        className="shrink-0"
      >
        <PlayGlyphIcon />
        <span className="sr-only">Send</span>
      </Button>
    </form>
  );
}
