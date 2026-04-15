"""Ingest router — kick a source manually and read cursor state."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from ...db.engine import session_scope
from ...db.models import IngestCursor
from ...worker import ingest_loop
from ..deps import AuthDep

router = APIRouter(prefix="/ingest", tags=["ingest"])


@router.get("/status")
def status(_auth: str = AuthDep) -> dict[str, Any]:
    with session_scope() as db:
        rows = db.execute(select(IngestCursor)).scalars().all()
        return {
            "cursors": [
                {
                    "source": r.source,
                    "key": r.key,
                    "cursor_value": r.cursor_value,
                    "last_run_at": r.last_run_at.isoformat() if r.last_run_at else None,
                }
                for r in rows
            ]
        }


@router.post("/run/{source}")
def run(source: str, _auth: str = AuthDep) -> dict[str, Any]:
    result = ingest_loop.run_ingest(source)
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("error", "ingest failed"))
    return result
