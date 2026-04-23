import { useEffect, useState } from "react";
import { toast } from "sonner";

import { ChatAPI } from "@/api/client";
import type { SkillProposalPayload } from "@/api/types";
import { CheckIcon } from "@/components/icons";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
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

export function SkillProposalModal({
  proposal,
  onClose,
}: {
  proposal: SkillProposalPayload | null;
  onClose: () => void;
}): JSX.Element {
  const [spec, setSpec] = useState<SkillProposalPayload | null>(proposal);
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    setSpec(proposal);
    setErr(null);
  }, [proposal]);

  const open = proposal !== null && spec !== null;

  const patch = <K extends keyof SkillProposalPayload>(
    key: K,
    value: SkillProposalPayload[K],
  ) => spec && setSpec({ ...spec, [key]: value });

  const submit = async () => {
    if (!spec) return;
    setSaving(true);
    setErr(null);
    try {
      await ChatAPI.confirmSkill(spec as unknown as Record<string, unknown>);
      toast.success(`Skill ${spec.slug} created`);
      onClose();
    } catch (e) {
      setErr(String(e));
    } finally {
      setSaving(false);
    }
  };

  const usesStr = (spec?.uses_skills ?? []).join(", ");

  return (
    <Dialog open={open} onOpenChange={(v) => !v && onClose()}>
      <DialogContent className="max-w-3xl">
        <DialogHeader>
          <Badge
            variant="secondary"
            className="w-fit border-transparent bg-primary/10 text-primary font-mono text-[0.625rem] uppercase tracking-[0.18em]"
          >
            proposed skill
          </Badge>
          <DialogTitle className="font-mono">{spec?.slug}</DialogTitle>
          <DialogDescription>
            Review the proposed skill before writing it to disk.
          </DialogDescription>
        </DialogHeader>

        {spec ? (
          <FieldGroup>
            <Field>
              <FieldLabel htmlFor="slug">slug</FieldLabel>
              <Input
                id="slug"
                className="font-mono"
                value={spec.slug}
                onChange={(e) => patch("slug", e.target.value)}
              />
            </Field>
            <Field>
              <FieldLabel htmlFor="description">description</FieldLabel>
              <Input
                id="description"
                value={spec.description}
                onChange={(e) => patch("description", e.target.value)}
              />
            </Field>
            <div className="grid grid-cols-2 gap-4">
              <Field>
                <FieldLabel htmlFor="schedule_cron">schedule_cron</FieldLabel>
                <Input
                  id="schedule_cron"
                  className="font-mono"
                  value={spec.schedule_cron ?? ""}
                  onChange={(e) => patch("schedule_cron", e.target.value || null)}
                  placeholder="optional"
                />
              </Field>
              <Field orientation="horizontal" className="self-end">
                <Switch
                  id="no_permission"
                  checked={!!spec.no_permission}
                  onCheckedChange={(v) => patch("no_permission", v)}
                />
                <FieldContent>
                  <FieldTitle>
                    <FieldLabel htmlFor="no_permission">no_permission</FieldLabel>
                  </FieldTitle>
                </FieldContent>
              </Field>
            </div>
            <Field>
              <FieldLabel htmlFor="uses_skills">uses_skills</FieldLabel>
              <Input
                id="uses_skills"
                className="font-mono"
                value={usesStr}
                onChange={(e) =>
                  patch(
                    "uses_skills",
                    e.target.value
                      .split(",")
                      .map((s) => s.trim())
                      .filter(Boolean),
                  )
                }
              />
              <FieldDescription>Comma-separated slugs.</FieldDescription>
            </Field>
            <Field>
              <FieldLabel htmlFor="body">body</FieldLabel>
              <Textarea
                id="body"
                rows={10}
                className="font-mono text-[13px] leading-relaxed"
                value={spec.body}
                onChange={(e) => patch("body", e.target.value)}
              />
            </Field>
          </FieldGroup>
        ) : null}

        {err ? (
          <Alert variant="destructive">
            <AlertTitle>Failed to save</AlertTitle>
            <AlertDescription>{err}</AlertDescription>
          </Alert>
        ) : null}

        <DialogFooter>
          <Button variant="ghost" onClick={onClose}>
            Cancel
          </Button>
          <Button disabled={saving} onClick={submit}>
            <CheckIcon data-icon="inline-start" />
            {saving ? "Saving…" : "Confirm & write"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
