import { formatDistanceToNow } from "date-fns";
import { toast } from "sonner";

import type { SideEffect } from "@/api/types";
import { UndoIcon } from "@/components/icons";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { TableCell, TableRow } from "@/components/ui/table";
import { useUndoSideEffect } from "@/hooks/useSideEffects";

export function SideEffectRow({ effect }: { effect: SideEffect }): JSX.Element {
  const undoMut = useUndoSideEffect();

  return (
    <TableRow>
      <TableCell>
        <Badge variant="outline" className="font-mono text-[0.6875rem]">
          {effect.kind}
        </Badge>
      </TableCell>
      <TableCell className="text-sm text-foreground">
        {effect.summary || <span className="text-muted-foreground">—</span>}
      </TableCell>
      <TableCell className="font-mono text-[0.75rem] text-muted-foreground">
        {effect.task_id ? effect.task_id.slice(0, 10) : "—"}
      </TableCell>
      <TableCell className="font-mono text-[0.75rem] text-muted-foreground">
        {formatDistanceToNow(new Date(effect.occurred_at), { addSuffix: true })}
      </TableCell>
      <TableCell className="text-right">
        {effect.reversible && !effect.undone_at ? (
          <Button
            variant="outline"
            size="xs"
            disabled={undoMut.isPending}
            onClick={() =>
              undoMut.mutate(effect.id, {
                onSuccess: () => toast.success("Side effect undone"),
                onError: (e) => toast.error(`Undo failed: ${e}`),
              })
            }
          >
            <UndoIcon data-icon="inline-start" />
            Undo
          </Button>
        ) : effect.undone_at ? (
          <Badge variant="secondary" className="font-mono text-[0.6875rem]">
            undone
          </Badge>
        ) : (
          <span className="font-mono text-[0.75rem] text-muted-foreground/60">—</span>
        )}
      </TableCell>
    </TableRow>
  );
}
