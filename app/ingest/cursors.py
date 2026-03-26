"""Per-source cursor store.

Wraps `ingest_cursor` so pollers can `get(source, key)` / `set(source, key, value)` without
touching SQLAlchemy directly.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import select

from ..db.engine import session_scope
from ..db.models import IngestCursor
from ..utils.timeparse import now_utc


def get(source: str, key: str = "default") -> Optional[str]:
    with session_scope() as db:
        row = db.execute(
            select(IngestCursor).where(IngestCursor.source == source, IngestCursor.key == key)
        ).scalars().first()
        return row.cursor_value if row else None


def set(source: str, value: str, key: str = "default") -> None:
    with session_scope() as db:
        row = db.execute(
            select(IngestCursor).where(IngestCursor.source == source, IngestCursor.key == key)
        ).scalars().first()
        if row:
            row.cursor_value = value
            row.last_run_at = now_utc()
        else:
            db.add(
                IngestCursor(source=source, key=key, cursor_value=value, last_run_at=now_utc())
            )


def touch(source: str, key: str = "default") -> None:
    with session_scope() as db:
        row = db.execute(
            select(IngestCursor).where(IngestCursor.source == source, IngestCursor.key == key)
        ).scalars().first()
        if row:
            row.last_run_at = now_utc()
        else:
            db.add(IngestCursor(source=source, key=key, cursor_value=None, last_run_at=now_utc()))
