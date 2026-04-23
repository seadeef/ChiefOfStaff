import { useEffect, useState } from "react";
import { toast } from "sonner";

import type { PendingAction } from "@/api/types";
import { CheckIcon, CloseIcon } from "@/components/icons";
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
import { Field, FieldDescription, FieldGroup, FieldLabel } from "@/components/ui/field";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Textarea } from "@/components/ui/textarea";
import { useActionMutations } from "@/hooks/useActions";

export function ApprovalModal({
  action,
  onClose,
}: {
  action: PendingAction | null;
  onClose: () => void;
}): JSX.Element {
  const { approve, reject } = useActionMutations();
  const [payload, setPayload] = useState<string>("");
  const [parseError, setParseError] = useState<string | null>(null);

  useEffect(() => {
    if (action) {
      setPayload(JSON.stringify(action.payload, null, 2));
      setParseError(null);
    }
  }, [action]);

  const open = action !== null;

  const submit = async (approved: boolean) => {
    if (!action) return;
    if (!approved) {
      await reject.mutateAsync(action.id);
      toast.success(`Rejected ${action.tool_name}`);
      onClose();
      return;
    }
    let edited: Record<string, unknown> | undefined;
    try {
      edited = JSON.parse(payload);
    } catch (e) {
      setParseError(String(e));
      return;
    }
    await approve.mutateAsync({ id: action.id, payload: edited });
    toast.success(`Approved ${action.tool_name}`);
    onClose();
  };

  return (
    <Dialog open={open} onOpenChange={(v) => !v && onClose()}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <div className="flex items-center gap-2">
            <Badge
              variant="secondary"
              className="border-transparent bg-primary/10 text-primary font-mono text-[0.625rem] uppercase tracking-[0.18em]"
            >
              approval requested
            </Badge>
          </div>
          <DialogTitle className="font-mono">{action?.tool_name}</DialogTitle>
          <DialogDescription>
            Edit the JSON payload below before approving, or reject to cancel.
          </DialogDescription>
        </DialogHeader>

        {action?.preview_text ? (
          <ScrollArea className="max-h-40 rounded-md border border-border bg-muted/30">
            <pre className="whitespace-pre-wrap px-3 py-2 font-mono text-[13px] leading-relaxed text-foreground/90">
              {action.preview_text}
            </pre>
          </ScrollArea>
        ) : null}

        <FieldGroup>
          <Field data-invalid={parseError ? true : undefined}>
            <FieldLabel htmlFor="payload">payload (editable json)</FieldLabel>
            <Textarea
              id="payload"
              value={payload}
              onChange={(e) => {
                setPayload(e.target.value);
                setParseError(null);
              }}
              rows={10}
              className="font-mono text-[13px]"
              aria-invalid={parseError ? true : undefined}
            />
            {parseError ? (
              <FieldDescription className="text-destructive">
                Invalid JSON: {parseError}
              </FieldDescription>
            ) : null}
          </Field>
        </FieldGroup>

        <DialogFooter>
          <Button
            variant="destructive"
            disabled={reject.isPending}
            onClick={() => submit(false)}
          >
            <CloseIcon data-icon="inline-start" />
            Reject
          </Button>
          <Button
            disabled={approve.isPending}
            onClick={() => submit(true)}
          >
            <CheckIcon data-icon="inline-start" />
            Approve &amp; run
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
