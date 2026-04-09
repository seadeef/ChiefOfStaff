"""Inbox router — raw ingested messages (the ground-truth feed)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from ...db.models import IngestedMessage
from ..deps import AuthDep, DbDep

router = APIRouter(prefix="/inbox", tags=["inbox"])


def _to_dict(m: IngestedMessage) -> dict[str, Any]:
    return {
        "id": m.id,
        "source": m.source,
        "source_id": m.source_id,
        "thread_key": m.thread_key,
        "sender": m.sender,
        "sender_display": m.sender_display,
        "recipients": list(m.recipients_json or []),
        "subject": m.subject,
        "body_text": m.body_text,
        "received_at": m.received_at.isoformat() if m.received_at else None,
        "triage_state": m.triage_state,
        "markdown_path": m.markdown_path,
        "rag_doc_id": m.rag_doc_id,
    }


@router.get("")
def list_inbox(
    limit: int = Query(default=50, ge=1, le=500),
    source: str | None = None,
    triage_state: str | None = None,
    db: Session = DbDep,
    _auth: str = AuthDep,
) -> dict[str, Any]:
    stmt = select(IngestedMessage).order_by(desc(IngestedMessage.received_at))
    if source:
        stmt = stmt.where(IngestedMessage.source == source)
    if triage_state:
        stmt = stmt.where(IngestedMessage.triage_state == triage_state)
    rows = db.execute(stmt.limit(limit)).scalars().all()
    return {"items": [_to_dict(r) for r in rows]}


@router.get("/{message_id}")
def get_inbox(message_id: str, db: Session = DbDep, _auth: str = AuthDep) -> dict[str, Any]:
    m = db.get(IngestedMessage, message_id)
    if not m:
        raise HTTPException(status_code=404, detail="message not found")
    return _to_dict(m)
