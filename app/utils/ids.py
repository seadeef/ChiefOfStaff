"""ULID-based primary-key generator. Sortable by time, 26 chars, URL-safe."""

from __future__ import annotations

try:
    from ulid import ULID  # python-ulid

    def new_id(prefix: str | None = None) -> str:
        ulid = str(ULID())
        return f"{prefix}_{ulid}" if prefix else ulid

except ImportError:  # pragma: no cover — fallback for environments without ulid
    import secrets
    import time

    def new_id(prefix: str | None = None) -> str:
        stub = f"{int(time.time()*1000):013x}{secrets.token_hex(6)}"
        return f"{prefix}_{stub}" if prefix else stub
