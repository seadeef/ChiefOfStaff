"""Tiny in-process pub/sub bus.

The SSE endpoint in `app/api/sse.py` subscribes via `subscribe()` and publishes via `publish()`.
Writes to `event_log` for durability so a page reload re-plays missed events (best-effort).
"""

from __future__ import annotations

import asyncio
import queue
import threading
from typing import Any

from ..db.engine import session_scope
from ..db.models import EventLog
from ..logging import get_logger

log = get_logger(__name__)

_SUBSCRIBERS: list["queue.Queue[tuple[str, dict[str, Any]]]"] = []
_LOCK = threading.Lock()


def publish(kind: str, payload: dict[str, Any]) -> None:
    try:
        with session_scope() as db:
            db.add(
                EventLog(
                    kind=kind,
                    task_id=payload.get("task_id"),
                    payload_json=payload,
                )
            )
    except Exception as e:  # pragma: no cover
        log.debug("event_log write failed for %s: %s", kind, e)

    with _LOCK:
        subs = list(_SUBSCRIBERS)
    for q in subs:
        try:
            q.put_nowait((kind, payload))
        except queue.Full:
            pass


def subscribe() -> "queue.Queue[tuple[str, dict[str, Any]]]":
    q: "queue.Queue[tuple[str, dict[str, Any]]]" = queue.Queue(maxsize=1024)
    with _LOCK:
        _SUBSCRIBERS.append(q)
    return q


def unsubscribe(q: "queue.Queue[tuple[str, dict[str, Any]]]") -> None:
    with _LOCK:
        if q in _SUBSCRIBERS:
            _SUBSCRIBERS.remove(q)


async def async_iter(q: "queue.Queue[tuple[str, dict[str, Any]]]"):
    loop = asyncio.get_running_loop()
    try:
        while True:
            item = await loop.run_in_executor(None, q.get)
            yield item
    finally:
        unsubscribe(q)
