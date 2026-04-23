import { useQuery } from "@tanstack/react-query";

import { InboxAPI } from "@/api/client";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Skeleton } from "@/components/ui/skeleton";

export function SourceBlock({ messageId }: { messageId: string }): JSX.Element | null {
  const { data, isLoading, error } = useQuery({
    queryKey: ["inbox", messageId],
    queryFn: () => InboxAPI.get(messageId),
  });

  if (isLoading) {
    return (
      <div className="rounded-lg border border-border bg-muted/40 p-4">
        <Skeleton className="mb-2 h-3 w-40" />
        <Skeleton className="mb-1.5 h-3 w-full" />
        <Skeleton className="h-3 w-3/4" />
      </div>
    );
  }
  if (error || !data) return null;

  return (
    <div className="overflow-hidden rounded-lg border border-border bg-muted/30">
      <div className="flex items-center justify-between border-b border-border/50 bg-muted/40 px-4 py-2">
        <div className="text-sm text-foreground">
          <span className="text-muted-foreground">from </span>
          <span className="font-medium">
            {data.sender_display || data.sender || "(unknown)"}
          </span>
          {data.subject ? (
            <>
              <span className="mx-2 text-muted-foreground">·</span>
              <span>{data.subject}</span>
            </>
          ) : null}
        </div>
        <span className="font-mono text-[0.625rem] uppercase tracking-[0.18em] text-muted-foreground">
          original message
        </span>
      </div>
      <ScrollArea className="max-h-64">
        <pre className="whitespace-pre-wrap px-4 py-3 font-mono text-[13px] leading-relaxed text-foreground/90">
          {data.body_text?.slice(0, 4000) || "(empty body)"}
        </pre>
      </ScrollArea>
    </div>
  );
}
