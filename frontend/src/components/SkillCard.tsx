import clsx from "clsx";
import { NavLink } from "react-router-dom";

import type { Skill } from "@/api/types";

import { ChipAutonomous } from "./ChipAutonomous";

export function SkillCard({ skill }: { skill: Skill }): JSX.Element {
  return (
    <NavLink
      to={`/skills/${skill.slug}`}
      className={({ isActive }) =>
        clsx(
          "block rounded border px-3 py-2 transition-colors",
          isActive
            ? "border-amber-400/40 bg-amber-400/5"
            : "border-ink-800 bg-ink-900/30 hover:border-ink-600",
        )
      }
    >
      <div className="flex items-center gap-2">
        <h3 className="text-sm font-medium text-ink-100">{skill.slug}</h3>
        {skill.source === "user_taught" ? (
          <span className="pill border-amber-400/60 text-amber-300">taught</span>
        ) : null}
        {skill.schedule_cron ? (
          <span className="pill border-cyan-500/60 text-cyan-300 font-mono">
            {skill.schedule_cron}
          </span>
        ) : null}
        <div className="ml-auto">
          <ChipAutonomous auto={!!skill.auto_execute_default} />
        </div>
      </div>
      <div className="mt-1 text-2xs text-ink-400 line-clamp-1">
        {String(skill.frontmatter["description"] ?? "")}
      </div>
      {skill.uses.length > 0 || skill.used_by.length > 0 ? (
        <div className="mt-1 flex flex-wrap gap-1.5 text-2xs font-mono text-ink-500">
          {skill.uses.length > 0 ? (
            <span>uses: {skill.uses.join(", ")}</span>
          ) : null}
          {skill.used_by.length > 0 ? (
            <span>used by: {skill.used_by.join(", ")}</span>
          ) : null}
        </div>
      ) : null}
    </NavLink>
  );
}
