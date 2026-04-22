import { useParams } from "react-router-dom";

import { SkillCard } from "@/components/SkillCard";
import { SkillEditor } from "@/components/SkillEditor";
import { useSkill, useSkills } from "@/hooks/useSkills";

export function SkillsPage(): JSX.Element {
  const { slug } = useParams();
  const { data: list } = useSkills();
  const { data: detail } = useSkill(slug ?? null);

  return (
    <div className="grid grid-cols-[280px_1fr] gap-6 h-[calc(100vh-6rem)]">
      <aside className="overflow-y-auto">
        <h1 className="text-xl font-semibold text-ink-100 mb-3">Skills</h1>
        <div className="space-y-1.5">
          {list?.items.map((s) => <SkillCard key={s.slug} skill={s} />)}
        </div>
      </aside>
      <section className="overflow-y-auto">
        {detail ? (
          <SkillEditor skill={detail} />
        ) : (
          <div className="text-sm text-ink-500">Select a skill on the left.</div>
        )}
      </section>
    </div>
  );
}
