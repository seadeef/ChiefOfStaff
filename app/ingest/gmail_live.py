"""Gmail live poller using the Gmail API history cursor.

Stubs gracefully when credentials are missing — `poll()` returns `[]` and logs a single INFO line.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..config import get_settings
from ..logging import get_logger
from ..utils.timeparse import now_utc, parse
from .base import Ingestor
from .markdown_writer import write_and_upsert

log = get_logger(__name__)


class GmailLiveIngestor(Ingestor):
    source = "gmail_live"

    def __init__(self):
        self._service = None

    def _get_service(self):
        if self._service is not None:
            return self._service
        settings = get_settings()
        token_path = Path(settings.absolute(settings.google_token_path))
        if not token_path.exists():
            return None
        try:
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build
        except ImportError:
            log.info("google libs not installed; gmail stubbed")
            return None
        try:
            creds = Credentials.from_authorized_user_file(str(token_path))
            self._service = build("gmail", "v1", credentials=creds, cache_discovery=False)
            return self._service
        except Exception as e:
            log.warning("gmail auth failed: %s", e)
            return None

    def poll(self) -> list[dict[str, Any]]:
        service = self._get_service()
        if service is None:
            log.debug("gmail_live stubbed (no credentials)")
            self.touch()
            return []

        cursor = self.get_cursor()
        out: list[dict[str, Any]] = []
        try:
            if cursor:
                changes = (
                    service.users()
                    .history()
                    .list(userId="me", startHistoryId=cursor, historyTypes=["messageAdded"])
                    .execute()
                )
                msg_ids: set[str] = set()
                for h in changes.get("history", []):
                    for m in h.get("messagesAdded", []) or []:
                        mid = m.get("message", {}).get("id")
                        if mid:
                            msg_ids.add(mid)
                new_history_id = changes.get("historyId") or cursor
            else:
                # first run: just mark current state; don't pull the world
                profile = service.users().getProfile(userId="me").execute()
                new_history_id = str(profile.get("historyId") or "")
                msg_ids = set()

            for mid in msg_ids:
                try:
                    msg = (
                        service.users()
                        .messages()
                        .get(userId="me", id=mid, format="full")
                        .execute()
                    )
                    item = self._store_message(msg)
                    if item:
                        out.append(item)
                except Exception as e:  # pragma: no cover
                    log.warning("gmail fetch %s failed: %s", mid, e)

            if new_history_id:
                self.set_cursor(str(new_history_id))
        except Exception as e:
            log.exception("gmail poll error: %s", e)
        return out

    def _store_message(self, msg: dict[str, Any]) -> dict[str, Any] | None:
        payload = msg.get("payload", {}) or {}
        headers = {h["name"].lower(): h["value"] for h in payload.get("headers", []) or []}
        subject = headers.get("subject", "")
        sender = _parse_email(headers.get("from", ""))
        sender_display = headers.get("from", "")
        recipients = [
            _parse_email(x)
            for x in (headers.get("to", "") + "," + headers.get("cc", "")).split(",")
            if x
        ]
        body_text = _extract_text(payload)
        received_at = parse(headers.get("date")) or now_utc()
        return write_and_upsert(
            source=self.source,
            source_id=str(msg.get("id")),
            thread_key=str(msg.get("threadId", "")),
            sender=sender,
            sender_display=sender_display,
            recipients=[r for r in recipients if r],
            subject=subject,
            body_text=body_text,
            received_at=received_at,
            raw_payload={"labelIds": msg.get("labelIds", []), "snippet": msg.get("snippet", "")},
        )


def _parse_email(s: str) -> str:
    if not s:
        return ""
    s = s.strip()
    if "<" in s and ">" in s:
        inner = s[s.index("<") + 1 : s.index(">")]
        return inner.strip().lower()
    return s.lower()


def _extract_text(payload: dict[str, Any]) -> str:
    import base64

    def _walk(p: dict[str, Any]) -> list[str]:
        if not p:
            return []
        mime = p.get("mimeType", "")
        if mime.startswith("multipart/"):
            out: list[str] = []
            for part in p.get("parts") or []:
                out.extend(_walk(part))
            return out
        data = (p.get("body") or {}).get("data")
        if not data:
            return []
        try:
            raw = base64.urlsafe_b64decode(data.encode("utf-8") + b"==").decode("utf-8", errors="replace")
        except Exception:
            return []
        if mime == "text/plain":
            return [raw]
        if mime == "text/html":
            return [_strip_html(raw)]
        return []

    return "\n\n".join(_walk(payload)).strip()


def _strip_html(h: str) -> str:
    try:
        from bs4 import BeautifulSoup

        return BeautifulSoup(h, "html.parser").get_text("\n", strip=True)
    except Exception:
        import re as _re

        return _re.sub(r"<[^>]+>", "", h)
