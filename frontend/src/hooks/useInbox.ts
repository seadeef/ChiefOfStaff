import { useQuery } from "@tanstack/react-query";

import { InboxAPI } from "@/api/client";

export function useInbox() {
  return useQuery({ queryKey: ["inbox"], queryFn: InboxAPI.list });
}

export function useInboxMessage(id: string | null) {
  return useQuery({
    queryKey: ["inbox", id],
    queryFn: () => (id ? InboxAPI.get(id) : Promise.reject()),
    enabled: !!id,
  });
}
