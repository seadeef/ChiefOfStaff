import { useEffect, useState } from "react";

import type { SkillDetail } from "@/api/types";
import { useSkillMutations } from "@/hooks/useSkills";

import { SkillLinkChip } from "./SkillLinkChip";

export function SkillEditor({ skill }: { skill: SkillDetail }): JSX.Element {
  const { run, patch, remove } = useSkillMutations();
  const [schedule, setSchedule] = useState<string>(skill.schedule_cron || "");
  const [noPerm, setNoPerm] = useState<boolean>(!!skill.auto_execute_default);
  const [body, setBody] = useState<string>(skill.body);

  useEffect(() => {
    setSchedule(skill.schedule_cron || "");
    setNoPerm(!!skill.auto_execute_default);
    setBody(skill.body);
  }, [skill.slug, skill.schedule_cron, skill.auto_execute_default, skill.body]);

  const save = () => {
    const fm: Record<string, unknown> = { ...skill.frontmatter };
    if (schedule.trim()) fm.schedule = schedule.trim();
    else delete fm.schedule;
    fm.no_permission = noPerm;
    patch.mutate({
      slug: skill.slug,
      body: { frontmatter: fm, body },
    });
  };

  return (
    <div className="space-y-4">
      <header className="flex flex-wrap items-center gap-2">
        <h2 className="text-lg font-medium text-ink-100">{skill.slug}</h2>
        <span className="pill border-ink-500/60 text-ink-400">{skill.source}</span>
        {skill.last_error ? (
          <span className="pill border-rose-500/60 text-rose-300">error</span>
        ) : null}
        <div className="ml-auto flex gap-2">
          <button type="button" className="btn" onClick={() => run.mutate(skill.slug)}>
            Run now
          </button>
          {skill.source === "user_taught" ? (
            <button
              type="button"
              className="btn-danger"
              onClick={() => {
                if (confirm(`Delete skill ${skill.slug}?`)) remove.mutate(skill.slug);
              }}
            >
              Delete
            </button>
          ) : null}
        </div>
      </header>

      <div className="grid grid-cols-[1fr_auto] items-end gap-3">
        <label className="block">
          <span className="block text-2xs font-mono uppercase tracking-[0.2em] text-ink-500 mb-1">
            schedule (cron)
          </span>
          <input
            className="input font-mono"
            value={schedule}
            onChange={(e) => setSchedule(e.target.value)}
            placeholder="e.g. 0 11 * * *"
          />
        </label>
        <label className="flex items-center gap-2">
          <input
            type="checkbox"
            checked={noPerm}
            onChange={(e) => setNoPerm(e.target.checked)}
          />
          <span className="text-sm text-ink-200">no_permission (autonomous)</span>
        </label>
      </div>

      {(skill.uses.length > 0 || skill.used_by.length > 0) && (
        <section>
          <div className="section-heading">composition</div>
          <div className="flex flex-wrap gap-2">
            {skill.uses.map((s) => (
              <SkillLinkChip key={`u-${s}`} slug={s} direction="uses" />
            ))}
            {skill.used_by.map((s) => (
              <SkillLinkChip key={`ub-${s}`} slug={s} direction="used_by" />
            ))}
          </div>
        </section>
      )}

      <label className="block">
        <span className="block text-2xs font-mono uppercase tracking-[0.2em] text-ink-500 mb-1">
          body (SKILL.md prompt)
        </span>
        <textarea
          rows={18}
          className="input font-mono text-[13px] leading-relaxed"
          value={body}
          onChange={(e) => setBody(e.target.value)}
        />
      </label>

      <div className="flex justify-end">
        <button
          type="button"
          className="btn-accent"
          disabled={patch.isPending}
          onClick={save}
        >
          Save
        </button>
      </div>
    </div>
  );
}
