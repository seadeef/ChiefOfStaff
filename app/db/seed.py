"""Seed the database with the singleton user row and upsert built-in skills from disk.

Idempotent: can be run many times. Called from `scripts/bootstrap_db.py` and opportunistically at
API startup.
"""

from __future__ import annotations

from sqlalchemy import select

from ..config import get_settings
from ..logging import get_logger
from .engine import session_scope
from .models import User

log = get_logger(__name__)


def ensure_user() -> User:
    settings = get_settings()
    with session_scope() as db:
        user = db.execute(select(User)).scalars().first()
        if user is None:
            user = User(
                email=settings.user_email,
                display_name=settings.user_name,
                title=settings.user_title,
                timezone=settings.user_tz,
            )
            db.add(user)
            log.info("seeded user %s", user.email)
        else:
            dirty = False
            if user.email != settings.user_email:
                user.email = settings.user_email
                dirty = True
            if user.display_name != settings.user_name:
                user.display_name = settings.user_name
                dirty = True
            if user.title != settings.user_title:
                user.title = settings.user_title
                dirty = True
            if user.timezone != settings.user_tz:
                user.timezone = settings.user_tz
                dirty = True
            if dirty:
                log.info("updated singleton user from .env")
        db.flush()
        db.refresh(user)
        return user


def seed_all() -> None:
    ensure_user()
    # skills are registered by `app.skills.loader.sync_from_disk()`; we import lazily so seeding
    # the DB doesn't pull in the (heavier) skill loader for callers that don't need it.
    try:
        from ..skills.loader import sync_from_disk

        sync_from_disk()
    except Exception as e:  # pragma: no cover — skill loader may be absent in early bootstrap
        log.warning("skill sync skipped: %s", e)
