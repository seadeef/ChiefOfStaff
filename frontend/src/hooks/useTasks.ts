import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { TaskAPI } from "@/api/client";

export function useTaskSections() {
  return useQuery({ queryKey: ["tasks", "sections"], queryFn: TaskAPI.sections });
}

export function useTask(id: string | null) {
  return useQuery({
    queryKey: ["tasks", id],
    queryFn: () => (id ? TaskAPI.get(id) : Promise.reject()),
    enabled: !!id,
  });
}

export function useTaskMutations() {
  const qc = useQueryClient();
  const inv = () => qc.invalidateQueries({ queryKey: ["tasks"] });

  return {
    cancel: useMutation({ mutationFn: TaskAPI.cancel, onSuccess: inv }),
    runNow: useMutation({ mutationFn: TaskAPI.runNow, onSuccess: inv }),
    patch: useMutation({
      mutationFn: ({ id, body }: { id: string; body: Record<string, unknown> }) =>
        TaskAPI.patch(id, body),
      onSuccess: inv,
    }),
    provideContext: useMutation({
      mutationFn: ({ id, answers }: { id: string; answers: Record<string, string> }) =>
        TaskAPI.provideContext(id, answers),
      onSuccess: inv,
    }),
    create: useMutation({ mutationFn: TaskAPI.create, onSuccess: inv }),
  };
}
