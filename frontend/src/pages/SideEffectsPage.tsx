import { useState } from "react";

import { SideEffectRow } from "@/components/SideEffectRow";
import { ZapChargeIcon } from "@/components/icons";
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/ui/empty";
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useSideEffects } from "@/hooks/useSideEffects";

const KIND_OPTIONS = [
  "email_sent",
  "event_created",
  "event_updated",
  "event_deleted",
  "doc_created",
  "slack_posted",
  "imessage_sent",
  "memory_written",
  "skill_created",
];

const ALL = "__all__";

export function SideEffectsPage(): JSX.Element {
  const [kind, setKind] = useState<string>(ALL);
  const { data, isLoading } = useSideEffects(kind === ALL ? undefined : kind);

  return (
    <div className="flex flex-col gap-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-foreground">
            Side Effects
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Everything the agent has done to the outside world &mdash; reversible where possible.
          </p>
        </div>
        <Select value={kind} onValueChange={setKind}>
          <SelectTrigger className="w-56">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectGroup>
              <SelectItem value={ALL}>all kinds</SelectItem>
              {KIND_OPTIONS.map((k) => (
                <SelectItem key={k} value={k} className="font-mono">
                  {k}
                </SelectItem>
              ))}
            </SelectGroup>
          </SelectContent>
        </Select>
      </header>

      <div className="overflow-hidden rounded-xl border border-border bg-card/30">
        {isLoading ? (
          <div className="flex flex-col gap-2 p-4">
            {Array.from({ length: 5 }).map((_, i) => (
              <Skeleton key={i} className="h-10 w-full" />
            ))}
          </div>
        ) : data?.items.length ? (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="font-mono text-[0.625rem] uppercase tracking-[0.18em]">
                  kind
                </TableHead>
                <TableHead className="font-mono text-[0.625rem] uppercase tracking-[0.18em]">
                  summary
                </TableHead>
                <TableHead className="font-mono text-[0.625rem] uppercase tracking-[0.18em]">
                  task
                </TableHead>
                <TableHead className="font-mono text-[0.625rem] uppercase tracking-[0.18em]">
                  when
                </TableHead>
                <TableHead className="text-right font-mono text-[0.625rem] uppercase tracking-[0.18em]">
                  undo
                </TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.items.map((e) => (
                <SideEffectRow key={e.id} effect={e} />
              ))}
            </TableBody>
          </Table>
        ) : (
          <Empty>
            <EmptyHeader>
              <EmptyMedia variant="icon">
                <ZapChargeIcon />
              </EmptyMedia>
              <EmptyTitle>No side effects recorded</EmptyTitle>
              <EmptyDescription>
                {kind === ALL
                  ? "The agent hasn't touched anything yet."
                  : `No side effects of kind ${kind}.`}
              </EmptyDescription>
            </EmptyHeader>
          </Empty>
        )}
      </div>
    </div>
  );
}
