import { useEffect, useState } from "react";
import { toast } from "sonner";

import type { SkillDetail } from "@/api/types";
import {
  CheckIcon,
  DeleteIcon,
  PlayGlyphIcon,
  AlertGlyphIcon,
} from "@/components/icons";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Field,
  FieldContent,
  FieldDescription,
  FieldGroup,
  FieldLabel,
  FieldTitle,
} from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { Textarea } from "@/components/ui/textarea";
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
    patch.mutate(
      { slug: skill.slug, body: { frontmatter: fm, body } },
      {
        onSuccess: () => toast.success("Skill saved"),
        onError: (e) => toast.error(`Save failed: ${e}`),
      },
    );
  };

  return (
    <div className="flex flex-col gap-6">
      <header className="flex flex-wrap items-center gap-2">
        <h2 className="font-mono text-xl font-semibold text-foreground">{skill.slug}</h2>
        <Badge variant="outline">{skill.source}</Badge>
        {skill.last_error ? (
          <Badge
            variant="secondary"
            className="border-transparent bg-destructive/10 text-destructive"
          >
            <AlertGlyphIcon data-icon="inline-start" />
            error
          </Badge>
        ) : null}
        <div className="ml-auto flex gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() =>
              run.mutate(skill.slug, {
                onSuccess: () => toast.success(`${skill.slug} queued`),
              })
            }
          >
            <PlayGlyphIcon data-icon="inline-start" />
            Run now
          </Button>
          {skill.source === "user_taught" ? (
            <Button
              variant="destructive"
              size="sm"
              onClick={() => {
                if (confirm(`Delete skill ${skill.slug}?`))
                  remove.mutate(skill.slug, {
                    onSuccess: () => toast.success("Skill deleted"),
                  });
              }}
            >
              <DeleteIcon data-icon="inline-start" />
              Delete
            </Button>
          ) : null}
        </div>
      </header>

      <FieldGroup>
        <Field>
          <FieldLabel htmlFor="schedule">schedule (cron)</FieldLabel>
          <Input
            id="schedule"
            className="font-mono"
            value={schedule}
            onChange={(e) => setSchedule(e.target.value)}
            placeholder="e.g. 0 11 * * *"
          />
          <FieldDescription>Leave empty for no automatic schedule.</FieldDescription>
        </Field>
        <Field orientation="horizontal">
          <Switch
            id="no_permission"
            checked={noPerm}
            onCheckedChange={setNoPerm}
          />
          <FieldContent>
            <FieldTitle>
              <FieldLabel htmlFor="no_permission">Autonomous</FieldLabel>
            </FieldTitle>
            <FieldDescription>
              Run without a human approval step (<span className="font-mono">no_permission</span>).
            </FieldDescription>
          </FieldContent>
        </Field>
      </FieldGroup>

      {(skill.uses.length > 0 || skill.used_by.length > 0) && (
        <section>
          <h3 className="mb-2 font-mono text-[0.6875rem] uppercase tracking-[0.2em] text-muted-foreground">
            composition
          </h3>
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

      <FieldGroup>
        <Field>
          <FieldLabel htmlFor="body">body (SKILL.md prompt)</FieldLabel>
          <Textarea
            id="body"
            rows={18}
            className="font-mono text-[13px] leading-relaxed"
            value={body}
            onChange={(e) => setBody(e.target.value)}
          />
        </Field>
      </FieldGroup>

      <div className="flex justify-end">
        <Button disabled={patch.isPending} onClick={save}>
          <CheckIcon data-icon="inline-start" />
          Save
        </Button>
      </div>
    </div>
  );
}
