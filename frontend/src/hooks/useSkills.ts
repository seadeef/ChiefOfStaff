import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { SkillAPI } from "@/api/client";

export function useSkills() {
  return useQuery({ queryKey: ["skills"], queryFn: SkillAPI.list });
}

export function useSkill(slug: string | null) {
  return useQuery({
    queryKey: ["skills", slug],
    queryFn: () => (slug ? SkillAPI.get(slug) : Promise.reject()),
    enabled: !!slug,
  });
}

export function useSkillMutations() {
  const qc = useQueryClient();
  const inv = () => qc.invalidateQueries({ queryKey: ["skills"] });
  return {
    run: useMutation({ mutationFn: SkillAPI.run, onSuccess: inv }),
    patch: useMutation({
      mutationFn: ({
        slug,
        body,
      }: {
        slug: string;
        body: { frontmatter: Record<string, unknown>; body?: string };
      }) => SkillAPI.patch(slug, body),
      onSuccess: inv,
    }),
    remove: useMutation({ mutationFn: SkillAPI.remove, onSuccess: inv }),
  };
}
