import { useParams } from "react-router-dom";

import { SkillCard } from "@/components/SkillCard";
import { SkillEditor } from "@/components/SkillEditor";
import { SkillIcon } from "@/components/icons";
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/ui/empty";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Skeleton } from "@/components/ui/skeleton";
import { useSkill, useSkills } from "@/hooks/useSkills";

export function SkillsPage(): JSX.Element {
  const { slug } = useParams();
  const { data: list, isLoading } = useSkills();
  const { data: detail } = useSkill(slug ?? null);

  return (
    <div className="grid h-[calc(100vh-9rem)] grid-cols-[320px_1fr] gap-6">
      <aside className="flex min-h-0 flex-col">
        <header className="mb-3 flex items-baseline gap-2">
          <h1 className="text-2xl font-semibold tracking-tight text-foreground">Skills</h1>
          {list?.items?.length ? (
            <span className="font-mono text-[0.6875rem] text-muted-foreground">
              {list.items.length}
            </span>
          ) : null}
        </header>
        <ScrollArea className="flex-1 -mx-1">
          <div className="flex flex-col gap-2 px-1 pb-4">
            {isLoading ? (
              Array.from({ length: 6 }).map((_, i) => (
                <Skeleton key={i} className="h-[68px] w-full rounded-lg" />
              ))
            ) : (
              list?.items.map((s) => <SkillCard key={s.slug} skill={s} />)
            )}
          </div>
        </ScrollArea>
      </aside>
      <section className="min-h-0 overflow-hidden rounded-xl border border-border bg-card/30">
        <ScrollArea className="h-full">
          <div className="p-6 md:p-8">
            {detail ? (
              <SkillEditor skill={detail} />
            ) : (
              <Empty className="h-full">
                <EmptyHeader>
                  <EmptyMedia variant="icon">
                    <SkillIcon />
                  </EmptyMedia>
                  <EmptyTitle>Select a skill</EmptyTitle>
                  <EmptyDescription>Choose one on the left to view or edit.</EmptyDescription>
                </EmptyHeader>
              </Empty>
            )}
          </div>
        </ScrollArea>
      </section>
    </div>
  );
}
