"""iMessage poller. Reads `~/Library/Messages/chat.db` in read-only mode.

Because that DB is WAL-locked by the Messages app, we snapshot it: copy chat.db + chat.db-wal +
chat.db-shm to a temp dir, then open the copy in read-only mode. The cursor is the max rowid seen.

Stubs on non-darwin or when the DB doesn't exist.
"""

from __future__ import annotations

import os
import shutil
import sqlite3
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from ..config import get_settings
from ..logging import get_logger
from ..utils.osascript import is_supported
from .base import Ingestor
from .markdown_writer import write_and_upsert

log = get_logger(__name__)

# iMessage stores dates as nanoseconds since 2001-01-01 00:00:00 UTC ("Mac absolute time")
_MAC_EPOCH = datetime(2001, 1, 1, tzinfo=timezone.utc)


def _mac_time_to_dt(ts: int | float | None) -> datetime:
    if ts is None:
        return datetime.now(timezone.utc)
    # newer macs store ns-precision; older used seconds
    ts = float(ts)
    seconds = ts / 1_000_000_000 if ts > 1e12 else ts
    try:
        return _MAC_EPOCH + timedelta(seconds=seconds)
    except (OverflowError, ValueError):
        return datetime.now(timezone.utc)


class IMessageIngestor(Ingestor):
    source = "imessage"

    def poll(self) -> list[dict[str, Any]]:
        if not is_supported():
            log.debug("imessage stubbed (not macOS)")
            self.touch()
            return []
        settings = get_settings()
        src = Path(os.path.expanduser(settings.imessage_db_path))
        if not src.exists():
            log.debug("imessage stubbed (chat.db missing at %s)", src)
            self.touch()
            return []

        with tempfile.TemporaryDirectory(prefix="imessage-snap-") as tmp:
            snap = Path(tmp) / "chat.db"
            try:
                shutil.copy2(src, snap)
                for suffix in ("-wal", "-shm"):
                    aux = src.with_name(src.name + suffix)
                    if aux.exists():
                        shutil.copy2(aux, snap.with_name(snap.name + suffix))
            except OSError as e:
                log.warning("imessage snapshot failed (full-disk-access?): %s", e)
                return []
            return self._read(snap)

    def _read(self, snap: Path) -> list[dict[str, Any]]:
        cursor = int(self.get_cursor() or "0")
        out: list[dict[str, Any]] = []
        try:
            con = sqlite3.connect(f"file:{snap}?mode=ro", uri=True, timeout=5)
            con.row_factory = sqlite3.Row
            cur = con.cursor()
            cur.execute(
                """
                SELECT m.ROWID AS rowid, m.text, m.date, m.is_from_me,
                       h.id AS handle_id, c.display_name AS chat_name, c.ROWID AS chat_rowid
                FROM message m
                LEFT JOIN handle h ON m.handle_id = h.ROWID
                LEFT JOIN chat_message_join cmj ON cmj.message_id = m.ROWID
                LEFT JOIN chat c ON cmj.chat_id = c.ROWID
                WHERE m.ROWID > ?
                ORDER BY m.ROWID ASC
                LIMIT 200
                """,
                (cursor,),
            )
            rows = cur.fetchall()
            con.close()
        except sqlite3.Error as e:
            log.warning("imessage snapshot read failed: %s", e)
            return []

        settings = get_settings()
        kevin = settings.imessage_kevin_handle or settings.user_email
        new_max = cursor
        for r in rows:
            text = r["text"]
            if not text:
                continue
            rowid = int(r["rowid"])
            new_max = max(new_max, rowid)
            handle = (r["handle_id"] or "me").strip()
            is_from_me = bool(r["is_from_me"])
            sender = kevin if is_from_me else handle
            chat_name = r["chat_name"] or handle or "(dm)"
            received = _mac_time_to_dt(r["date"])
            out.append(
                write_and_upsert(
                    source=self.source,
                    source_id=str(rowid),
                    thread_key=str(r["chat_rowid"] or handle),
                    sender=sender,
                    sender_display=handle,
                    recipients=[kevin] if not is_from_me else [handle],
                    subject=f"iMessage {chat_name}",
                    body_text=text,
                    received_at=received,
                    raw_payload={"rowid": rowid, "is_from_me": is_from_me},
                    extra_metadata={"channel": chat_name},
                )
            )
        if new_max > cursor:
            self.set_cursor(str(new_max))
        return out
