"""Durable side-effect log.

Anything that mutates the outside world — a sent email, a created calendar event, a new doc,
a slack post, an imessage, a memory write — ends up here. Keeps the audit trail independent
of task lifecycle (the task may be cancelled or overwritten; the side-effects remain).
"""

from __future__ import annotations

from typing import Any, Optional

from sqlalchemy import desc, select

from ..db.engine import session_scope
from ..db.models import SideEffect
from ..logging import get_logger
from ..utils.timeparse import now_utc

log = get_logger(__name__)


def emit(
    *,
    kind: str,
    summary: str,
    payload: dict[str, Any] | None = None,
    task_id: Optional[str] = None,
    step_id: Optional[str] = None,
    external_id: Optional[str] = None,
    reversible: bool = False,
    undo_payload: dict[str, Any] | None = None,
) -> str:
    with session_scope() as db:
        row = SideEffect(
            task_id=task_id,
            step_id=step_id,
            kind=kind,
            external_id=external_id,
            summary=summary,
            payload_json=payload or {},
            occurred_at=now_utc(),
            reversible=reversible,
            undo_payload_json=undo_payload or {},
        )
        db.add(row)
        db.flush()
        log.info("side_effect %s id=%s: %s", kind, row.id, summary)
        return row.id


def get(side_effect_id: str) -> Optional[dict[str, Any]]:
    with session_scope() as db:
        r = db.get(SideEffect, side_effect_id)
        return _to_dict(r) if r else None


def list_effects(
    *,
    kind: Optional[str] = None,
    task_id: Optional[str] = None,
    since: Optional[str] = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    with session_scope() as db:
        stmt = select(SideEffect).order_by(desc(SideEffect.occurred_at))
        if kind:
            stmt = stmt.where(SideEffect.kind == kind)
        if task_id:
            stmt = stmt.where(SideEffect.task_id == task_id)
        if since:
            from ..utils.timeparse import parse as _p

            dt = _p(since)
            if dt:
                stmt = stmt.where(SideEffect.occurred_at >= dt)
        rows = db.execute(stmt.limit(limit)).scalars().all()
        return [_to_dict(r) for r in rows]


def mark_undone(side_effect_id: str) -> Optional[dict[str, Any]]:
    with session_scope() as db:
        r = db.get(SideEffect, side_effect_id)
        if not r:
            return None
        r.undone_at = now_utc()
        db.flush()
        return _to_dict(r)


def _to_dict(r: SideEffect) -> dict[str, Any]:
    return {
        "id": r.id,
        "task_id": r.task_id,
        "step_id": r.step_id,
        "kind": r.kind,
        "external_id": r.external_id,
        "summary": r.summary,
        "payload": r.payload_json or {},
        "occurred_at": r.occurred_at.isoformat() if r.occurred_at else None,
        "reversible": bool(r.reversible),
        "undo_payload": r.undo_payload_json or {},
        "undone_at": r.undone_at.isoformat() if r.undone_at else None,
    }
