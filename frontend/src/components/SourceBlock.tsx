import { useQuery } from "@tanstack/react-query";

import { InboxAPI } from "@/api/client";

export function SourceBlock({ messageId }: { messageId: string }): JSX.Element | null {
  const { data, isLoading, error } = useQuery({
    queryKey: ["inbox", messageId],
    queryFn: () => InboxAPI.get(messageId),
  });

  if (isLoading) {
    return <div className="source-block text-ink-500">loading original…</div>;
  }
  if (error || !data) return null;

  return (
    <div className="relative">
      <div className="absolute right-2 top-1.5 select-none text-2xs uppercase tracking-[0.2em] text-ink-500 font-mono">
        original message (verbatim)
      </div>
      <div className="source-block pt-7">
        <div className="mb-2 text-ink-400">
          <span className="text-ink-500">from</span>{" "}
          {data.sender_display || data.sender || "(unknown)"}
          {data.subject ? (
            <>
              {" "}
              <span className="text-ink-500">· subject</span> {data.subject}
            </>
          ) : null}
        </div>
        {data.body_text?.slice(0, 4000) || "(empty body)"}
      </div>
    </div>
  );
}
