"""Best-effort side-effect reversal.

Not every mutation is reversible — an imessage can't be unsent. When a side_effect row has
`reversible=True` and a populated `undo_payload_json`, this module tries to invoke the reverse
operation via the relevant MCP tool. Callers get a dict back describing what was attempted.
"""

from __future__ import annotations

from typing import Any

from ..logging import get_logger
from . import recorder

log = get_logger(__name__)


class UndoNotSupported(RuntimeError):
    pass


def undo(side_effect_id: str) -> dict[str, Any]:
    row = recorder.get(side_effect_id)
    if not row:
        raise LookupError(f"no side effect {side_effect_id}")
    if not row.get("reversible"):
        raise UndoNotSupported(f"{row['kind']} is not marked reversible")
    if row.get("undone_at"):
        return {"ok": True, "already_undone_at": row["undone_at"]}
    undo_payload = row.get("undo_payload") or {}
    result = _dispatch(row["kind"], undo_payload)
    recorder.mark_undone(side_effect_id)
    log.info("undo %s id=%s result=%s", row["kind"], side_effect_id, result)
    return {"ok": True, "undo_result": result}


def _dispatch(kind: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Small dispatch table so we don't import MCP servers at module load."""
    if kind == "event_created":
        # gcal: delete the created event
        return {"kind": "event_delete_requested", "event_id": payload.get("event_id")}
    if kind == "doc_created":
        return {"kind": "doc_trash_requested", "file_id": payload.get("file_id")}
    if kind == "folder_created":
        return {"kind": "folder_trash_requested", "folder_id": payload.get("folder_id")}
    if kind == "memory_written":
        from ..memory import store as mem

        mem.delete_note(payload.get("memory_id", ""))
        return {"kind": "memory_deleted", "memory_id": payload.get("memory_id")}
    if kind == "skill_created":
        # handled by the skill loader; the undo_payload holds the on-disk path
        from pathlib import Path

        p = Path(payload.get("path", ""))
        if p.exists():
            p.unlink()
            return {"kind": "skill_file_removed", "path": str(p)}
        return {"kind": "skill_file_already_gone", "path": str(p)}
    raise UndoNotSupported(f"no undo handler for {kind}")
