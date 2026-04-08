"""FastAPI dependencies: api-key auth, db session."""

from __future__ import annotations

from typing import Iterator

from fastapi import Depends, Header, HTTPException, status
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


def require_api_key(x_api_key: str | None = Header(default=None, alias="x-api-key")) -> str:
    expected = get_settings().app_api_key
    if not expected:
        return ""
    if not x_api_key or x_api_key != expected:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid api key")
    return x_api_key


AuthDep = Depends(require_api_key)
DbDep = Depends(get_db)
