import { NavLink } from "react-router-dom";

import type { Skill } from "@/api/types";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

import { ChipAutonomous } from "./ChipAutonomous";

export function SkillCard({ skill }: { skill: Skill }): JSX.Element {
  const description = String(skill.frontmatter["description"] ?? "");
  return (
    <NavLink
      to={`/skills/${skill.slug}`}
      className={({ isActive }) =>
        cn(
          "block rounded-lg border px-3.5 py-3 transition-all",
          isActive
            ? "border-primary/40 bg-primary/[0.06] shadow-sm"
            : "border-border/60 bg-card/30 hover:border-border hover:bg-card/70",
        )
      }
    >
      <div className="flex items-center gap-2">
        <h3 className="truncate font-mono text-sm font-medium text-foreground">
          {skill.slug}
        </h3>
        {skill.source === "user_taught" ? (
          <Badge
            variant="secondary"
            className="border-transparent bg-primary/10 text-primary"
          >
            taught
          </Badge>
        ) : null}
        {skill.schedule_cron ? (
          <Badge variant="outline" className="font-mono text-[0.6875rem]">
            {skill.schedule_cron}
          </Badge>
        ) : null}
        <div className="ml-auto">
          <ChipAutonomous auto={!!skill.auto_execute_default} />
        </div>
      </div>
      {description ? (
        <p className="mt-1.5 line-clamp-2 text-xs text-muted-foreground">
          {description}
        </p>
      ) : null}
      {skill.uses.length > 0 || skill.used_by.length > 0 ? (
        <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 font-mono text-[0.6875rem] text-muted-foreground/80">
          {skill.uses.length > 0 ? <span>uses: {skill.uses.join(", ")}</span> : null}
          {skill.used_by.length > 0 ? (
            <span>used by: {skill.used_by.join(", ")}</span>
          ) : null}
        </div>
      ) : null}
    </NavLink>
  );
}
