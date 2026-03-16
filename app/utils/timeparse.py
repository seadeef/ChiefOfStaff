"""Time parsing used across the app: ISO 8601 in/out, naive-safe, tz-aware comparisons."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from dateutil import parser as _dparser


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def iso(dt: datetime | None) -> Optional[str]:
    if dt is None:
        return None
    return to_utc(dt).isoformat()


def parse(s: str | None) -> Optional[datetime]:
    if not s:
        return None
    try:
        return to_utc(_dparser.isoparse(s))
    except (ValueError, TypeError):
        try:
            return to_utc(_dparser.parse(s))
        except Exception:
            return None


def fmt_relative(dt: datetime | None, ref: datetime | None = None) -> str:
    if dt is None:
        return ""
    ref = ref or now_utc()
    delta = (to_utc(dt) - to_utc(ref)).total_seconds()
    future = delta >= 0
    s = abs(delta)
    if s < 60:
        q = f"{int(s)}s"
    elif s < 3600:
        q = f"{int(s/60)}m"
    elif s < 86_400:
        q = f"{int(s/3600)}h"
    else:
        q = f"{int(s/86_400)}d"
    return f"in {q}" if future else f"{q} ago"
