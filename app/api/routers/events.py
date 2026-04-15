"""Recent `event_log` entries (for debugging / replay UI)."""

from __future__ import annotations

from fastapi import APIRouter, Query
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from ...db.models import EventLog
from ..deps import AuthDep, DbDep

router = APIRouter(prefix="/events-log", tags=["events"])


@router.get("")
def list_events(
    limit: int = Query(default=100, ge=1, le=500),
    kind: str | None = None,
    task_id: str | None = None,
    db: Session = DbDep,
    _auth: str = AuthDep,
) -> dict:
    stmt = select(EventLog).order_by(desc(EventLog.ts))
    if kind:
        stmt = stmt.where(EventLog.kind == kind)
    if task_id:
        stmt = stmt.where(EventLog.task_id == task_id)
    rows = db.execute(stmt.limit(limit)).scalars().all()
    return {
        "items": [
            {
                "id": r.id,
                "ts": r.ts.isoformat() if r.ts else None,
                "kind": r.kind,
                "task_id": r.task_id,
                "payload": r.payload_json or {},
            }
            for r in rows
        ]
    }
