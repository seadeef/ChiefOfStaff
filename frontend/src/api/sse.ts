import { useEffect, useRef } from "react";

import { API_BASE, API_KEY } from "./client";

export type EventHandler = (kind: string, data: unknown) => void;

/**
 * EventSource can't send custom headers, so we pass the api key as a query param.
 * The `require_api_key` dependency on the backend accepts it as a fallback.
 */
export function useEventSource(onEvent: EventHandler, enabled = true): void {
  const handlerRef = useRef(onEvent);
  handlerRef.current = onEvent;

  useEffect(() => {
    if (!enabled) return;
    const url = `${API_BASE}/events?api_key=${encodeURIComponent(API_KEY)}`;
    const es = new EventSource(url);

    const handle = (evt: MessageEvent) => {
      try {
        const data = JSON.parse(evt.data);
        handlerRef.current(evt.type, data);
      } catch {
        handlerRef.current(evt.type, evt.data);
      }
    };

    const kinds = [
      "ready",
      "heartbeat",
      "task.updated",
      "inbox.new",
      "action.awaiting",
      "action.auto_executed",
      "side_effect.recorded",
      "skill.registered",
      "ingest.finished",
    ];
    kinds.forEach((k) => es.addEventListener(k, handle));
    es.onerror = (e) => {
      // let it auto-reconnect; surface a console entry for dev
      console.warn("SSE error", e);
    };
    return () => {
      kinds.forEach((k) => es.removeEventListener(k, handle));
      es.close();
    };
  }, [enabled]);
}
