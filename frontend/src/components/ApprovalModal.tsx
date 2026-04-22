import { useEffect, useState } from "react";

import type { PendingAction } from "@/api/types";
import { useActionMutations } from "@/hooks/useActions";

export function ApprovalModal({
  action,
  onClose,
}: {
  action: PendingAction | null;
  onClose: () => void;
}): JSX.Element | null {
  const { approve, reject } = useActionMutations();
  const [payload, setPayload] = useState<string>("");

  useEffect(() => {
    if (action) setPayload(JSON.stringify(action.payload, null, 2));
  }, [action]);

  if (!action) return null;

  const submit = async (approved: boolean) => {
    if (!approved) {
      await reject.mutateAsync(action.id);
      onClose();
      return;
    }
    let edited: Record<string, unknown> | undefined;
    try {
      edited = JSON.parse(payload);
    } catch {
      edited = undefined;
    }
    await approve.mutateAsync({ id: action.id, payload: edited });
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center bg-ink-950/80 p-6 pt-20">
      <div className="w-full max-w-2xl rounded border border-ink-700 bg-ink-900 p-5 shadow-xl">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <div className="text-2xs font-mono uppercase tracking-[0.2em] text-ink-500">
              approval requested
            </div>
            <h3 className="text-lg font-medium">{action.tool_name}</h3>
          </div>
          <button type="button" onClick={onClose} className="btn">
            Close
          </button>
        </div>
        {action.preview_text ? (
          <pre className="source-block mb-3 max-h-40 overflow-auto">{action.preview_text}</pre>
        ) : null}
        <label className="block">
          <span className="block text-2xs font-mono uppercase tracking-[0.2em] text-ink-500 mb-1">
            payload (editable json)
          </span>
          <textarea
            value={payload}
            onChange={(e) => setPayload(e.target.value)}
            rows={10}
            className="input font-mono"
          />
        </label>
        <div className="mt-4 flex justify-end gap-2">
          <button
            type="button"
            className="btn-danger"
            onClick={() => submit(false)}
            disabled={reject.isPending}
          >
            Reject
          </button>
          <button
            type="button"
            className="btn-accent"
            onClick={() => submit(true)}
            disabled={approve.isPending}
          >
            Approve &amp; run
          </button>
        </div>
      </div>
    </div>
  );
}
