import type { Workflow } from "@/api/types";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

export function WorkflowCard({ workflow }: { workflow: Workflow }): JSX.Element {
  return (
    <Card>
      <CardHeader>
        <div className="flex items-start gap-2">
          <div className="min-w-0 flex-1">
            <CardTitle className="text-base">{workflow.name}</CardTitle>
            {workflow.description ? (
              <CardDescription className="mt-1">{workflow.description}</CardDescription>
            ) : null}
          </div>
          <div className="flex shrink-0 gap-1">
            <Badge
              variant="secondary"
              className="border-transparent bg-emerald-500/15 text-emerald-200 font-mono"
            >
              {workflow.success_count}✓
            </Badge>
            <Badge
              variant="secondary"
              className="border-transparent bg-destructive/10 text-destructive font-mono"
            >
              {workflow.failure_count}✗
            </Badge>
          </div>
        </div>
      </CardHeader>
      {workflow.trigger_hints.length > 0 ? (
        <CardContent>
          <div className="flex flex-wrap gap-1.5">
            {workflow.trigger_hints.map((t) => (
              <Badge key={t} variant="outline" className="font-mono text-[0.6875rem]">
                {t}
              </Badge>
            ))}
          </div>
        </CardContent>
      ) : null}
    </Card>
  );
}
