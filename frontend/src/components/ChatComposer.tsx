import { useState } from "react";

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
      className="flex gap-2"
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      <input
        className="input"
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Ask, or describe a new skill…"
        disabled={disabled}
      />
      <button type="submit" className="btn-accent" disabled={disabled || !text.trim()}>
        Send
      </button>
    </form>
  );
}
