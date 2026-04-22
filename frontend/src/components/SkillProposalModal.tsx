import { useEffect, useState } from "react";

import { ChatAPI } from "@/api/client";
import type { SkillProposalPayload } from "@/api/types";

export function SkillProposalModal({
  proposal,
  onClose,
}: {
  proposal: SkillProposalPayload | null;
  onClose: () => void;
}): JSX.Element | null {
  const [spec, setSpec] = useState<SkillProposalPayload | null>(proposal);
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    setSpec(proposal);
    setErr(null);
  }, [proposal]);

  if (!spec) return null;

  const patch = <K extends keyof SkillProposalPayload>(
    key: K,
    value: SkillProposalPayload[K],
  ) => setSpec({ ...spec, [key]: value });

  const submit = async () => {
    setSaving(true);
    setErr(null);
    try {
      await ChatAPI.confirmSkill(spec as unknown as Record<string, unknown>);
      onClose();
    } catch (e) {
      setErr(String(e));
    } finally {
      setSaving(false);
    }
  };

  const usesStr = (spec.uses_skills ?? []).join(", ");

  return (
    <div className="fixed inset-0 z-40 flex items-start justify-center bg-ink-950/85 p-6 pt-16">
      <div className="w-full max-w-3xl rounded border border-ink-700 bg-ink-900 p-5 shadow-2xl">
        <header className="mb-4 flex items-center justify-between">
          <div>
            <div className="text-2xs font-mono uppercase tracking-[0.2em] text-ink-500">
              proposed skill
            </div>
            <h3 className="text-lg font-medium text-ink-100">{spec.slug}</h3>
          </div>
          <button type="button" className="btn" onClick={onClose}>
            Close
          </button>
        </header>

        <div className="space-y-3">
          <label className="block">
            <span className="block text-2xs font-mono uppercase tracking-[0.2em] text-ink-500 mb-1">
              slug
            </span>
            <input
              className="input font-mono"
              value={spec.slug}
              onChange={(e) => patch("slug", e.target.value)}
            />
          </label>
          <label className="block">
            <span className="block text-2xs font-mono uppercase tracking-[0.2em] text-ink-500 mb-1">
              description
            </span>
            <input
              className="input"
              value={spec.description}
              onChange={(e) => patch("description", e.target.value)}
            />
          </label>
          <div className="grid grid-cols-2 gap-3">
            <label className="block">
              <span className="block text-2xs font-mono uppercase tracking-[0.2em] text-ink-500 mb-1">
                schedule_cron
              </span>
              <input
                className="input font-mono"
                value={spec.schedule_cron ?? ""}
                onChange={(e) => patch("schedule_cron", e.target.value || null)}
                placeholder="optional"
              />
            </label>
            <label className="flex items-center gap-2 pt-5">
              <input
                type="checkbox"
                checked={!!spec.no_permission}
                onChange={(e) => patch("no_permission", e.target.checked)}
              />
              <span className="text-sm text-ink-200">no_permission</span>
            </label>
          </div>
          <label className="block">
            <span className="block text-2xs font-mono uppercase tracking-[0.2em] text-ink-500 mb-1">
              uses_skills (comma-separated slugs)
            </span>
            <input
              className="input font-mono"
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
          </label>
          <label className="block">
            <span className="block text-2xs font-mono uppercase tracking-[0.2em] text-ink-500 mb-1">
              body
            </span>
            <textarea
              rows={10}
              className="input font-mono text-[13px] leading-relaxed"
              value={spec.body}
              onChange={(e) => patch("body", e.target.value)}
            />
          </label>
        </div>

        {err ? (
          <div className="mt-3 rounded border border-rose-500/40 bg-rose-500/5 p-2 text-sm text-rose-200">
            {err}
          </div>
        ) : null}

        <div className="mt-4 flex justify-end gap-2">
          <button type="button" className="btn" onClick={onClose}>
            Cancel
          </button>
          <button type="button" className="btn-accent" disabled={saving} onClick={submit}>
            {saving ? "Saving…" : "Confirm & write"}
          </button>
        </div>
      </div>
    </div>
  );
}
