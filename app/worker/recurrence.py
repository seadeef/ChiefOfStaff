"""Cron helper — `compute_next_run(cron_expr, base) -> datetime|None`."""

from __future__ import annotations

from datetime import datetime

from ..logging import get_logger

log = get_logger(__name__)


def compute_next_run(cron_expr: str, base: datetime) -> datetime | None:
    try:
        from croniter import croniter

        it = croniter(cron_expr, base)
        return it.get_next(datetime)
    except Exception as e:  # pragma: no cover
        log.warning("cron parse failed for %r: %s", cron_expr, e)
        return None
