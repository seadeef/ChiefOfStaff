import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { SideEffectAPI } from "@/api/client";

export function useSideEffects(kind?: string) {
  return useQuery({
    queryKey: ["side_effects", kind ?? "all"],
    queryFn: () => SideEffectAPI.list(kind ? { kind } : undefined),
  });
}

export function useUndoSideEffect() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: SideEffectAPI.undo,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["side_effects"] }),
  });
}
