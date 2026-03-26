"""Shared ingestor base class. Every pipeline is:

    class MyIngestor(Ingestor):
        source = "..."
        def poll(self) -> list[dict]: ...

The worker simply calls `.poll()` and expects a list of summaries (what got written). The base
handles cursor housekeeping and common error reporting.
"""

from __future__ import annotations

from typing import Any, Iterable

from ..logging import get_logger
from . import cursors

log = get_logger(__name__)


class Ingestor:
    source: str = "base"

    def poll(self) -> list[dict[str, Any]]:  # pragma: no cover — override
        raise NotImplementedError

    def get_cursor(self, key: str = "default") -> str | None:
        return cursors.get(self.source, key)

    def set_cursor(self, value: str, key: str = "default") -> None:
        cursors.set(self.source, value, key)

    def touch(self, key: str = "default") -> None:
        cursors.touch(self.source, key)

    def safe_poll(self) -> dict[str, Any]:
        try:
            results = self.poll()
            return {"source": self.source, "ok": True, "count": len(results), "items": results}
        except Exception as e:
            log.exception("ingest %s failed: %s", self.source, e)
            return {"source": self.source, "ok": False, "error": str(e)}


def summarize(results: Iterable[dict[str, Any]]) -> dict[str, Any]:
    sources: dict[str, int] = {}
    ok = True
    for r in results:
        src = r.get("source", "?")
        sources[src] = sources.get(src, 0) + int(r.get("count", 0))
        if not r.get("ok", True):
            ok = False
    return {"ok": ok, "sources": sources}
