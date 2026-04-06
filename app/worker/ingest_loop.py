"""Ingest dispatcher called on cron ticks by the scheduler."""

from __future__ import annotations

from typing import Any

from ..agent import events
from ..ingest.gdrive import GdriveIngestor
from ..ingest.gmail_live import GmailLiveIngestor
from ..ingest.imessage import IMessageIngestor
from ..ingest.institutional_docs import InstitutionalDocsIngestor
from ..ingest.slack_live import SlackLiveIngestor
from ..logging import get_logger

log = get_logger(__name__)

_INGESTORS = {
    "gmail_live": GmailLiveIngestor,
    "gdrive": GdriveIngestor,
    "slack": SlackLiveIngestor,
    "imessage": IMessageIngestor,
    "institutional_docs": InstitutionalDocsIngestor,
}


def run_ingest(source: str) -> dict[str, Any]:
    cls = _INGESTORS.get(source)
    if cls is None:
        return {"ok": False, "error": f"unknown source {source}"}
    result = cls().safe_poll()
    events.publish(
        "ingest.finished",
        {"source": source, "count": result.get("count", 0), "ok": result.get("ok", True)},
    )
    if result.get("count"):
        events.publish("inbox.new", {"source": source, "count": result.get("count", 0)})
    return result


def run_all() -> list[dict[str, Any]]:
    return [run_ingest(src) for src in _INGESTORS]
