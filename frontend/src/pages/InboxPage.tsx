import { useState } from "react";

import { InboxItem } from "@/components/InboxItem";
import { MailIcon } from "@/components/icons";
import { Badge } from "@/components/ui/badge";
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/ui/empty";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import { useInbox, useInboxMessage } from "@/hooks/useInbox";

export function InboxPage(): JSX.Element {
  const { data, isLoading } = useInbox();
  const [selected, setSelected] = useState<string | null>(null);
  const { data: detail } = useInboxMessage(selected);

  return (
    <div className="grid h-[calc(100vh-9rem)] grid-cols-[340px_1fr] gap-6">
      <section className="flex min-h-0 flex-col">
        <header className="mb-3 flex items-baseline gap-2">
          <h1 className="text-2xl font-semibold tracking-tight text-foreground">Inbox</h1>
          {data?.items?.length ? (
            <span className="font-mono text-[0.6875rem] text-muted-foreground">
              {data.items.length}
            </span>
          ) : null}
        </header>
        <ScrollArea className="flex-1 -mx-1">
          <div className="flex flex-col gap-2 px-1 pb-4">
            {isLoading ? (
              Array.from({ length: 6 }).map((_, i) => (
                <Skeleton key={i} className="h-[74px] w-full rounded-lg" />
              ))
            ) : data?.items?.length ? (
              data.items.map((m) => (
                <InboxItem
                  key={m.id}
                  message={m}
                  active={selected === m.id}
                  onSelect={() => setSelected(m.id)}
                />
              ))
            ) : (
              <Empty className="rounded-xl border border-dashed border-border">
                <EmptyHeader>
                  <EmptyMedia variant="icon">
                    <MailIcon />
                  </EmptyMedia>
                  <EmptyTitle>Inbox empty</EmptyTitle>
                  <EmptyDescription>Incoming messages will appear here.</EmptyDescription>
                </EmptyHeader>
              </Empty>
            )}
          </div>
        </ScrollArea>
      </section>

      <section className="min-h-0 overflow-hidden rounded-xl border border-border bg-card/30">
        {detail ? (
          <div className="flex h-full flex-col">
            <header className="flex flex-col gap-2 px-6 pb-4 pt-5">
              <div className="flex items-center gap-2 font-mono text-[0.6875rem] uppercase tracking-[0.18em] text-muted-foreground">
                <Badge variant="outline" className="font-mono text-[0.6875rem]">
                  {detail.source}
                </Badge>
                <span>·</span>
                <span>{detail.triage_state}</span>
              </div>
              <h2 className="text-xl font-semibold text-foreground">
                {detail.subject || "(no subject)"}
              </h2>
              <div className="text-sm text-muted-foreground">
                from{" "}
                <span className="text-foreground">
                  {detail.sender_display || detail.sender || "(unknown)"}
                </span>
              </div>
            </header>
            <Separator />
            <ScrollArea className="flex-1">
              <pre className="whitespace-pre-wrap px-6 py-5 font-mono text-[13px] leading-relaxed text-foreground/90">
                {detail.body_text || "(empty)"}
              </pre>
            </ScrollArea>
          </div>
        ) : (
          <Empty className="h-full">
            <EmptyHeader>
              <EmptyMedia variant="icon">
                <MailIcon />
              </EmptyMedia>
              <EmptyTitle>No message selected</EmptyTitle>
              <EmptyDescription>Pick a thread on the left.</EmptyDescription>
            </EmptyHeader>
          </Empty>
        )}
      </section>
    </div>
  );
}
