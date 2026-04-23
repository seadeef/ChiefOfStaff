import { toast } from "sonner";

import type { MemoryNote } from "@/api/types";
import { DeleteIcon, PinGlyphIcon } from "@/components/icons";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardAction,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { useMemoryMutations } from "@/hooks/useMemory";

export function MemoryPanel({ note }: { note: MemoryNote }): JSX.Element {
  const { patchNote, deleteNote } = useMemoryMutations();

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex flex-wrap items-center gap-2 text-base">
          {note.pinned ? (
            <Badge
              variant="secondary"
              className="border-transparent bg-primary/10 text-primary"
            >
              <PinGlyphIcon data-icon="inline-start" />
              pinned
            </Badge>
          ) : null}
          <Badge variant="outline">importance {note.importance}</Badge>
          <span className="text-foreground">{note.topic}</span>
        </CardTitle>
        <CardAction>
          <div className="flex gap-1.5">
            <Button
              variant="ghost"
              size="sm"
              onClick={() =>
                patchNote.mutate(
                  { id: note.id, patch: { pinned: !note.pinned } },
                  {
                    onSuccess: () =>
                      toast.success(note.pinned ? "Unpinned" : "Pinned"),
                  },
                )
              }
            >
              <PinGlyphIcon data-icon="inline-start" />
              {note.pinned ? "Unpin" : "Pin"}
            </Button>
            <Button
              variant="ghost"
              size="icon-sm"
              onClick={() =>
                deleteNote.mutate(note.id, {
                  onSuccess: () => toast.success("Note deleted"),
                })
              }
            >
              <DeleteIcon />
            </Button>
          </div>
        </CardAction>
      </CardHeader>
      <CardContent>
        <p className="whitespace-pre-wrap text-sm text-foreground/90">{note.content}</p>
        {note.tags.length > 0 ? (
          <div className="mt-3 flex flex-wrap gap-1.5">
            {note.tags.map((t) => (
              <Badge key={t} variant="outline" className="font-mono text-[0.6875rem]">
                {t}
              </Badge>
            ))}
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}
