import { ChatPane } from "@/components/ChatPane";

export function ChatPage(): JSX.Element {
  return (
    <div className="flex min-h-0 flex-1 flex-col gap-6">
      <header className="shrink-0">
        <h1 className="text-2xl font-semibold tracking-tight text-foreground">Chat</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Ask questions, queue tasks, or describe a new skill &mdash; confirmations appear as modals.
        </p>
      </header>
      <ChatPane />
    </div>
  );
}
