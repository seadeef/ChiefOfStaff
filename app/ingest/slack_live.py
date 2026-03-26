"""Slack poller.

Pulls conversations list, then per-channel `conversations.history` since the last cursor timestamp.
Stubs when no token exists.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..config import get_settings
from ..logging import get_logger
from ..utils.timeparse import now_utc
from .base import Ingestor
from .markdown_writer import write_and_upsert

log = get_logger(__name__)


class SlackLiveIngestor(Ingestor):
    source = "slack"

    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is not None:
            return self._client
        settings = get_settings()
        token_path = Path(settings.absolute(settings.slack_token_path))
        if not token_path.exists():
            return None
        try:
            data = json.loads(token_path.read_text("utf-8"))
        except Exception as e:
            log.warning("slack token load failed: %s", e)
            return None
        token = data.get("access_token") or data.get("authed_user", {}).get("access_token")
        if not token:
            return None
        try:
            from slack_sdk import WebClient
        except ImportError:
            log.info("slack_sdk not installed; slack stubbed")
            return None
        self._client = WebClient(token=token)
        return self._client

    def poll(self) -> list[dict[str, Any]]:
        client = self._get_client()
        if client is None:
            log.debug("slack stubbed (no token)")
            self.touch()
            return []

        out: list[dict[str, Any]] = []
        try:
            resp = client.conversations_list(types="public_channel,private_channel,im,mpim", limit=200)
            channels = resp.get("channels") or []
            for ch in channels:
                cid = ch.get("id")
                if not cid:
                    continue
                cursor_key = f"channel:{cid}"
                last_ts = self.get_cursor(cursor_key) or "0"
                try:
                    history = client.conversations_history(
                        channel=cid, oldest=last_ts, limit=100
                    )
                except Exception as e:  # pragma: no cover — e.g. missing scopes
                    log.debug("slack history %s failed: %s", cid, e)
                    continue
                for msg in history.get("messages") or []:
                    item = self._store_msg(ch, msg)
                    if item:
                        out.append(item)
                if history.get("messages"):
                    self.set_cursor(history["messages"][0]["ts"], cursor_key)
        except Exception as e:
            log.exception("slack poll error: %s", e)
        return out

    def _store_msg(self, channel: dict[str, Any], msg: dict[str, Any]) -> dict[str, Any] | None:
        ts = msg.get("ts")
        if not ts:
            return None
        ch_name = channel.get("name") or channel.get("user") or channel.get("id", "dm")
        ch_id = channel.get("id")
        user = msg.get("user") or msg.get("bot_id") or "unknown"
        text = msg.get("text", "")
        received_at = _ts_to_dt(ts)
        subject = f"#{ch_name}: {text[:80]}" if text else f"#{ch_name}"
        return write_and_upsert(
            source=self.source,
            source_id=f"{ch_id}:{ts}",
            thread_key=msg.get("thread_ts") or ts,
            sender=user,
            sender_display=user,
            recipients=[ch_id or ch_name],
            subject=subject,
            body_text=text,
            received_at=received_at,
            raw_payload={"channel_id": ch_id, "channel_name": ch_name, "ts": ts},
            extra_metadata={"channel": ch_name},
        )


def _ts_to_dt(ts: str):
    try:
        from datetime import datetime, timezone

        return datetime.fromtimestamp(float(ts), tz=timezone.utc)
    except (TypeError, ValueError):
        return now_utc()
