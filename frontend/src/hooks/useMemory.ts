import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { MemoryAPI } from "@/api/client";

export function useMemoryNotes() {
  return useQuery({ queryKey: ["memory", "notes"], queryFn: MemoryAPI.notes });
}
export function usePeople() {
  return useQuery({ queryKey: ["memory", "people"], queryFn: MemoryAPI.people });
}
export function useWorkflows() {
  return useQuery({ queryKey: ["memory", "workflows"], queryFn: MemoryAPI.workflows });
}

export function useMemoryMutations() {
  const qc = useQueryClient();
  const inv = () => qc.invalidateQueries({ queryKey: ["memory"] });
  return {
    createNote: useMutation({ mutationFn: MemoryAPI.createNote, onSuccess: inv }),
    patchNote: useMutation({
      mutationFn: ({ id, patch }: { id: string; patch: Record<string, unknown> }) =>
        MemoryAPI.patchNote(id, patch),
      onSuccess: inv,
    }),
    deleteNote: useMutation({ mutationFn: MemoryAPI.deleteNote, onSuccess: inv }),
    upsertPerson: useMutation({ mutationFn: MemoryAPI.upsertPerson, onSuccess: inv }),
    upsertWorkflow: useMutation({ mutationFn: MemoryAPI.upsertWorkflow, onSuccess: inv }),
  };
}
