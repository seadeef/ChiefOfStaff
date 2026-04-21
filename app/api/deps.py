"""FastAPI dependencies: api-key auth, db session.

The header-based `x-api-key` path is the default. The `api_key` query-string fallback is here
because browsers can't set custom headers on `EventSource` — the frontend hits `/events?api_key=...`.
Anywhere else the header path keeps the key out of URLs/logs.
"""

from __future__ import annotations

from typing import Iterator

from fastapi import Depends, Header, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db.engine import get_session


def get_db() -> Iterator[Session]:
    session = get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def require_api_key(
    x_api_key: str | None = Header(default=None, alias="x-api-key"),
    api_key: str | None = Query(default=None),
) -> str:
    expected = get_settings().app_api_key
    if not expected:
        return ""
    candidate = x_api_key or api_key
    if not candidate or candidate != expected:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid api key")
    return candidate


AuthDep = Depends(require_api_key)
DbDep = Depends(get_db)
