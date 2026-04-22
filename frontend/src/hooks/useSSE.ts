import { useQueryClient } from "@tanstack/react-query";
import { useCallback } from "react";

import { useEventSource } from "@/api/sse";

/** Invalidate React-Query caches when matching SSE events arrive. */
export function useSSEInvalidation() {
  const qc = useQueryClient();

  const handle = useCallback(
    (kind: string) => {
      if (kind.startsWith("task.")) {
        qc.invalidateQueries({ queryKey: ["tasks"] });
      } else if (kind.startsWith("action.")) {
        qc.invalidateQueries({ queryKey: ["actions"] });
        qc.invalidateQueries({ queryKey: ["tasks"] });
      } else if (kind === "inbox.new") {
        qc.invalidateQueries({ queryKey: ["inbox"] });
      } else if (kind === "side_effect.recorded") {
        qc.invalidateQueries({ queryKey: ["side_effects"] });
      } else if (kind === "skill.registered") {
        qc.invalidateQueries({ queryKey: ["skills"] });
      } else if (kind === "ingest.finished") {
        qc.invalidateQueries({ queryKey: ["inbox"] });
        qc.invalidateQueries({ queryKey: ["ingest"] });
      }
    },
    [qc],
  );

  useEventSource(handle, true);
}
