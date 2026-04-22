import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { ActionAPI } from "@/api/client";

export function useAwaitingActions() {
  return useQuery({ queryKey: ["actions", "awaiting"], queryFn: ActionAPI.awaiting });
}
export function useAutoRunningActions() {
  return useQuery({ queryKey: ["actions", "auto-running"], queryFn: ActionAPI.autoRunning });
}

export function useActionMutations() {
  const qc = useQueryClient();
  const inv = () => {
    qc.invalidateQueries({ queryKey: ["actions"] });
    qc.invalidateQueries({ queryKey: ["tasks"] });
  };
  return {
    approve: useMutation({
      mutationFn: ({ id, payload }: { id: string; payload?: Record<string, unknown> }) =>
        ActionAPI.approve(id, payload),
      onSuccess: inv,
    }),
    reject: useMutation({ mutationFn: ActionAPI.reject, onSuccess: inv }),
  };
}
