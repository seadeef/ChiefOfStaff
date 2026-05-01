import { useState } from "react";

import { ChevronRightIcon, SearchIcon, SkillIcon } from "@/components/icons";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

export type ChatMsg =
  | { role: "user"; text: string }
  | { role: "assistant"; text: string }
  | { role: "tool"; text: string }
  | {
      role: "tool_card";
      tool: string;
      summary: string;
      detail: string;
    }
  | {
      role: "skill_card";
      slug: string;
      description: string;
      schedule_cron?: string | null;
      allowed_tools?: string[];
      uses_skills?: string[];
      body: string;
    };

export function ChatMessage({ msg }: { msg: ChatMsg }): JSX.Element {
  if (msg.role === "tool") {
    return (
      <div className="self-start rounded-md bg-muted/40 px-3 py-1.5 font-mono text-[0.75rem] text-muted-foreground">
        <span className="text-foreground/60">{msg.text}</span>
      </div>
    );
  }

  if (msg.role === "tool_card") {
    return <ToolCard tool={msg.tool} summary={msg.summary} detail={msg.detail} />;
  }

  if (msg.role === "skill_card") {
    return (
      <SkillCard
        slug={msg.slug}
        description={msg.description}
        schedule_cron={msg.schedule_cron}
        allowed_tools={msg.allowed_tools}
        uses_skills={msg.uses_skills}
        body={msg.body}
      />
    );
  }

  const isUser = msg.role === "user";

  return (
    <div
      className={cn(
        "max-w-[80%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed whitespace-pre-wrap shadow-sm",
        isUser
          ? "self-end rounded-br-sm bg-primary text-primary-foreground"
          : "self-start rounded-bl-sm border border-border bg-card text-foreground",
      )}
    >
      {msg.text || (isUser ? "" : <span className="text-muted-foreground">…</span>)}
    </div>
  );
}

function ExpandableCard({
  icon,
  badge,
  title,
  subtitle,
  children,
  accent = "muted",
}: {
  icon: JSX.Element;
  badge: string;
  title: string;
  subtitle: string;
  children: React.ReactNode;
  accent?: "muted" | "primary";
}): JSX.Element {
  const [open, setOpen] = useState(false);
  return (
    <div
      className={cn(
        "group max-w-[80%] self-start overflow-hidden rounded-xl border bg-card text-left shadow-sm transition-colors",
        accent === "primary"
          ? "border-primary/30 hover:border-primary/50"
          : "border-border hover:border-foreground/30",
      )}
    >
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center gap-3 px-3.5 py-2.5"
        aria-expanded={open}
      >
        <div
          className={cn(
            "flex size-7 shrink-0 items-center justify-center rounded-md",
            accent === "primary"
              ? "bg-primary/10 text-primary"
              : "bg-muted text-muted-foreground",
          )}
        >
          {icon}
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <Badge
              variant="secondary"
              className={cn(
                "border-transparent font-mono text-[0.625rem] uppercase tracking-[0.16em]",
                accent === "primary"
                  ? "bg-primary/10 text-primary"
                  : "bg-muted text-muted-foreground",
              )}
            >
              {badge}
            </Badge>
            <span className="truncate font-mono text-[0.8rem] text-foreground">{title}</span>
          </div>
          <div className="mt-0.5 truncate text-[0.78rem] text-muted-foreground">
            {subtitle}
          </div>
        </div>
        <ChevronRightIcon
          className={cn(
            "size-4 shrink-0 text-muted-foreground transition-transform",
            open && "rotate-90",
          )}
        />
      </button>
      {open ? (
        <div className="border-t border-border bg-muted/20 px-3.5 py-3 text-[0.8rem] leading-relaxed">
          {children}
        </div>
      ) : null}
    </div>
  );
}

function ToolCard({
  tool,
  summary,
  detail,
}: {
  tool: string;
  summary: string;
  detail: string;
}): JSX.Element {
  return (
    <ExpandableCard
      icon={<SearchIcon className="size-3.5" />}
      badge="tool"
      title={tool}
      subtitle={summary}
    >
      <pre className="whitespace-pre-wrap font-mono text-[0.75rem] text-foreground/80">
        {detail}
      </pre>
    </ExpandableCard>
  );
}

function SkillCard({
  slug,
  description,
  schedule_cron,
  allowed_tools,
  uses_skills,
  body,
}: {
  slug: string;
  description: string;
  schedule_cron?: string | null;
  allowed_tools?: string[];
  uses_skills?: string[];
  body: string;
}): JSX.Element {
  return (
    <ExpandableCard
      icon={<SkillIcon className="size-3.5" />}
      badge="skill created"
      title={slug}
      subtitle={description}
      accent="primary"
    >
      <div className="space-y-3">
        <dl className="grid grid-cols-[max-content_1fr] gap-x-3 gap-y-1 font-mono text-[0.72rem]">
          {schedule_cron ? (
            <>
              <dt className="text-muted-foreground">schedule</dt>
              <dd className="text-foreground">{schedule_cron}</dd>
            </>
          ) : null}
          {allowed_tools && allowed_tools.length ? (
            <>
              <dt className="text-muted-foreground">allowed_tools</dt>
              <dd className="text-foreground">{allowed_tools.join(", ")}</dd>
            </>
          ) : null}
          {uses_skills && uses_skills.length ? (
            <>
              <dt className="text-muted-foreground">uses_skills</dt>
              <dd className="text-foreground">{uses_skills.join(", ")}</dd>
            </>
          ) : null}
        </dl>
        <pre className="max-h-80 overflow-auto whitespace-pre-wrap rounded-md border border-border bg-background p-2.5 font-mono text-[0.72rem] leading-relaxed text-foreground/85">
          {body}
        </pre>
      </div>
    </ExpandableCard>
  );
}
