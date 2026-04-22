import { ChatPane } from "@/components/ChatPane";

export function ChatPage(): JSX.Element {
  return (
    <div>
      <header className="mb-4">
        <h1 className="text-xl font-semibold text-ink-100">Chat</h1>
        <p className="text-sm text-ink-500">
          Ask questions, queue tasks, or describe a new skill — confirmations appear as modals.
        </p>
      </header>
      <ChatPane />
    </div>
  );
}
