import { MemoryPanel } from "@/components/MemoryPanel";
import { PersonCard } from "@/components/PersonCard";
import { WorkflowCard } from "@/components/WorkflowCard";
import { BrainIcon, UserGlyphIcon, WorkflowIcon } from "@/components/icons";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useMemoryNotes, usePeople, useWorkflows } from "@/hooks/useMemory";

export function MemoryPage(): JSX.Element {
  const notes = useMemoryNotes();
  const people = usePeople();
  const workflows = useWorkflows();

  return (
    <div className="flex flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight text-foreground">Memory</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Notes, people, and learned workflows.
        </p>
      </header>

      <Tabs defaultValue="notes">
        <TabsList>
          <TabsTrigger value="notes">
            <BrainIcon data-icon="inline-start" />
            Notes
            {notes.data?.items?.length ? (
              <span className="ml-1 text-muted-foreground">
                {notes.data.items.length}
              </span>
            ) : null}
          </TabsTrigger>
          <TabsTrigger value="people">
            <UserGlyphIcon data-icon="inline-start" />
            People
            {people.data?.items?.length ? (
              <span className="ml-1 text-muted-foreground">
                {people.data.items.length}
              </span>
            ) : null}
          </TabsTrigger>
          <TabsTrigger value="workflows">
            <WorkflowIcon data-icon="inline-start" />
            Workflows
            {workflows.data?.items?.length ? (
              <span className="ml-1 text-muted-foreground">
                {workflows.data.items.length}
              </span>
            ) : null}
          </TabsTrigger>
        </TabsList>

        <TabsContent value="notes" className="mt-6">
          {notes.isLoading ? (
            <Skeletons />
          ) : notes.data?.items.length ? (
            <div className="flex flex-col gap-3">
              {notes.data.items.map((n) => (
                <MemoryPanel key={n.id} note={n} />
              ))}
            </div>
          ) : (
            <EmptyState title="No notes yet" description="Memories will accrue here as the agent learns." />
          )}
        </TabsContent>

        <TabsContent value="people" className="mt-6">
          {people.isLoading ? (
            <Skeletons />
          ) : people.data?.items.length ? (
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {people.data.items.map((p) => (
                <PersonCard key={p.id} person={p} />
              ))}
            </div>
          ) : (
            <EmptyState title="No people yet" description="Contacts show up once they're recognized." />
          )}
        </TabsContent>

        <TabsContent value="workflows" className="mt-6">
          {workflows.isLoading ? (
            <Skeletons />
          ) : workflows.data?.items.length ? (
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {workflows.data.items.map((w) => (
                <WorkflowCard key={w.id} workflow={w} />
              ))}
            </div>
          ) : (
            <EmptyState title="No workflows yet" description="Recurring patterns will appear here." />
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}

function Skeletons(): JSX.Element {
  return (
    <div className="flex flex-col gap-3">
      {Array.from({ length: 3 }).map((_, i) => (
        <Skeleton key={i} className="h-24 w-full rounded-xl" />
      ))}
    </div>
  );
}

function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <Empty className="rounded-xl border border-dashed border-border">
      <EmptyHeader>
        <EmptyMedia variant="icon">
          <BrainIcon />
        </EmptyMedia>
        <EmptyTitle>{title}</EmptyTitle>
        <EmptyDescription>{description}</EmptyDescription>
      </EmptyHeader>
    </Empty>
  );
}
