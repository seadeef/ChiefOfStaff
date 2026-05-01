"""Monitor loop: gc orphaned RAG rows, tick health pings.

Most monitor logic lives inside `task_pump._handle_monitoring`; this module is for background
housekeeping: orphaned RAG rows, cron-skill re-registration, and publishing a heartbeat event so
the frontend can display liveness.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import select

from ..agent import events
from ..db.engine import session_scope
from ..db.models import IngestedMessage, RagDocument
from ..logging import get_logger
from ..rag.store import get_store

log = get_logger(__name__)


def tick() -> dict[str, Any]:
    orphans = _gc_rag()
    events.publish("heartbeat", {"ok": True, "rag_orphans_removed": orphans})
    return {"rag_orphans_removed": orphans}


def _gc_rag() -> int:
    """Delete rag_document rows whose source is an ingested_message that no longer exists."""
    removed = 0
    store = get_store()
    with session_scope() as db:
        live_message_ids = {
            m.id for m in db.execute(select(IngestedMessage)).scalars().all()
        }
        # Materialize (id, metadata) tuples while still in the session so the deletion loop below
        # doesn't try to lazy-load attributes on detached ORM instances.
        candidates = [
            (r.id, r.metadata_json or {})
            for r in db.execute(select(RagDocument)).scalars().all()
        ]
    for rag_id, meta in candidates:
        mid = meta.get("ingested_message_id")
        if mid and mid not in live_message_ids:
            try:
                store.delete(rag_id)
                removed += 1
            except Exception as e:  # pragma: no cover
                log.warning("rag gc failed for %s: %s", rag_id, e)
    return removed
