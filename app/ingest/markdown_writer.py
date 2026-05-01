"""Shared markdown-writer for all ingestion sources.

Output shape follows the existing `gmail_to_qmd.py` convention: YAML frontmatter + body, all under
`data/ingested/<source>/<year>/<slug>.md`. The writer also inserts/updates the `ingested_message`
row and mirror-indexes the file into RAG.
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from sqlalchemy import select

from ..config import get_settings
from ..db.engine import session_scope
from ..db.models import IngestedMessage
from ..logging import get_logger
from ..rag.store import get_store
from ..utils.markdown import dump as md_dump
from ..utils.timeparse import iso, now_utc, parse

log = get_logger(__name__)

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def slugify(s: str, max_len: int = 80) -> str:
    base = _SLUG_RE.sub("-", s.lower()).strip("-") or "item"
    return base[:max_len]


def sender_is_allowed(sender: str | None) -> bool:
    """Match `sender` against `APP_TRIAGE_ALLOWED_SENDERS`. Empty allowlist → everyone allowed."""
    patterns = get_settings().triage_allowed_senders_list
    if not patterns:
        return True
    if not sender:
        return False
    s = sender.strip().lower()
    for p in patterns:
        if p.startswith("@"):
            # domain match: `@uclaacm.com` matches anything ending in that domain
            if s.endswith(p):
                return True
        elif p.endswith("*"):
            # prefix match: `+1310555*` matches phone-number senders
            if s.startswith(p[:-1]):
                return True
        elif s == p:
            return True
    return False


def _path_for(source: str, received_at: datetime | None, slug: str) -> Path:
    settings = get_settings()
    year = (received_at or now_utc()).strftime("%Y")
    month = (received_at or now_utc()).strftime("%m")
    return settings.ingest_dir_path / source / year / month / f"{slug}.md"


def write_and_upsert(
    *,
    source: str,
    source_id: str,
    thread_key: Optional[str],
    sender: Optional[str],
    sender_display: Optional[str],
    recipients: list[str] | None,
    subject: Optional[str],
    body_text: Optional[str],
    body_html: Optional[str] = None,
    received_at: datetime | None = None,
    raw_payload: dict[str, Any] | None = None,
    extra_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Write markdown, upsert `ingested_message`, and index into RAG.

    Returns the ingested_message row as a dict.
    """
    received_at = received_at or now_utc()
    frontmatter: dict[str, Any] = {
        "source": source,
        "source_id": source_id,
        "thread_key": thread_key,
        "sender": sender,
        "sender_display": sender_display,
        "recipients": recipients or [],
        "subject": subject or "",
        "received_at": iso(received_at),
    }
    if extra_metadata:
        frontmatter.update(extra_metadata)

    title_bits = [subject, sender_display or sender, source_id]
    slug = slugify("-".join(filter(None, title_bits))) or slugify(source_id)
    path = _path_for(source, received_at, slug)
    path.parent.mkdir(parents=True, exist_ok=True)

    body = f"# {subject or '(no subject)'}\n\n{body_text or ''}"
    path.write_text(md_dump(frontmatter, body), encoding="utf-8")

    with session_scope() as db:
        row = db.execute(
            select(IngestedMessage).where(
                IngestedMessage.source == source,
                IngestedMessage.source_id == source_id,
            )
        ).scalars().first()
        if row is None:
            # Allowlist gate: senders not on the list are inserted with state=skipped so they
            # show up in the inbox UI but never enter the triage queue.
            initial_state = "pending" if sender_is_allowed(sender) else "skipped"
            row = IngestedMessage(
                source=source,
                source_id=source_id,
                thread_key=thread_key,
                sender=sender,
                sender_display=sender_display,
                recipients_json=recipients or [],
                subject=subject,
                body_text=body_text,
                body_html=body_html,
                received_at=received_at,
                raw_payload_json=raw_payload or {},
                markdown_path=str(path),
                triage_state=initial_state,
                triage_at=now_utc() if initial_state == "skipped" else None,
            )
            db.add(row)
        else:
            row.thread_key = thread_key or row.thread_key
            row.sender = sender or row.sender
            row.sender_display = sender_display or row.sender_display
            row.recipients_json = recipients or row.recipients_json
            row.subject = subject or row.subject
            row.body_text = body_text or row.body_text
            row.body_html = body_html or row.body_html
            row.received_at = received_at or row.received_at
            row.raw_payload_json = raw_payload or row.raw_payload_json
            row.markdown_path = str(path)
        db.flush()
        msg_id = row.id

    try:
        rag_doc_id = get_store().add_file(
            path,
            source=source,
            source_ref=source_id,
            extra_metadata={
                "ingested_message_id": msg_id,
                "thread_key": thread_key or "",
            },
        )
        if rag_doc_id:
            with session_scope() as db:
                mm = db.get(IngestedMessage, msg_id)
                if mm:
                    mm.rag_doc_id = rag_doc_id
    except Exception as e:  # pragma: no cover
        log.warning("rag mirror for %s/%s skipped: %s", source, source_id, e)

    return {
        "id": msg_id,
        "path": str(path),
        "source": source,
        "source_id": source_id,
        "subject": subject,
        "received_at": iso(received_at),
    }


def parse_received_at(raw: Any) -> datetime | None:
    if raw is None:
        return None
    if isinstance(raw, datetime):
        return raw
    return parse(str(raw))
