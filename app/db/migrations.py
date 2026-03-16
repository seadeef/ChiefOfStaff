"""Tiny hand-rolled migration runner.

We don't need Alembic's branching/down-grades for a single-user dev tool — `create_all` plus a
`schema_version` row gives us the same guarantee (idempotent bootstrap). If the schema ever grows
past what `create_all` can handle, we upgrade to Alembic.
"""

from __future__ import annotations

from sqlalchemy import select

from ..logging import get_logger
from .engine import get_engine, session_scope
from .models import Base, SchemaVersion

log = get_logger(__name__)

SCHEMA_VERSION = 1


def init_db() -> None:
    engine = get_engine()
    Base.metadata.create_all(engine)
    with session_scope() as db:
        current = db.execute(select(SchemaVersion)).scalars().first()
        if current is None:
            db.add(SchemaVersion(version=SCHEMA_VERSION))
            log.info("schema initialized at v%s", SCHEMA_VERSION)
        elif current.version != SCHEMA_VERSION:
            log.warning(
                "schema_version mismatch: db=%s, code=%s — leaving as-is", current.version, SCHEMA_VERSION
            )
