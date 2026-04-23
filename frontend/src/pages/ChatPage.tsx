import { ChatPane } from "@/components/ChatPane";

export function ChatPage(): JSX.Element {
  return (
    <div className="flex flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight text-foreground">Chat</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Ask questions, queue tasks, or describe a new skill &mdash; confirmations appear as modals.
        </p>
      </header>
      <ChatPane />
    </div>
  );
}
