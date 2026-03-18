"""Memory retrieval used by `memory_injector`.

Retrieves top-k structured memory (notes + people + workflows) relevant to a keyword/email set.
Returns lightweight dicts the prompt injector can stringify straight into the system prompt.
"""

from __future__ import annotations

import re
from typing import Any, Iterable

from sqlalchemy import or_, select

from ..db.engine import session_scope
from ..db.models import MemoryNote, Person, Workflow
from ..logging import get_logger
from .store import _note_to_dict, _person_to_dict, _workflow_to_dict

log = get_logger(__name__)

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9_\-]{2,}")


def extract_keywords(*texts: str, limit: int = 12) -> list[str]:
    bag: dict[str, int] = {}
    for t in texts:
        if not t:
            continue
        for m in _WORD_RE.findall(t.lower()):
            if m in _STOPWORDS:
                continue
            bag[m] = bag.get(m, 0) + 1
    return [w for w, _ in sorted(bag.items(), key=lambda kv: (-kv[1], kv[0]))][:limit]


def extract_emails(*texts: str) -> list[str]:
    emails: set[str] = set()
    for t in texts:
        if not t:
            continue
        for m in _EMAIL_RE.findall(t):
            emails.add(m.lower())
    return sorted(emails)


def retrieve_notes(keywords: Iterable[str], limit: int = 8) -> list[dict[str, Any]]:
    terms = [k for k in keywords if k]
    if not terms:
        return []
    with session_scope() as db:
        clauses = []
        for term in terms:
            like = f"%{term}%"
            clauses.append(MemoryNote.topic.ilike(like))
            clauses.append(MemoryNote.content.ilike(like))
        stmt = (
            select(MemoryNote)
            .where(or_(*clauses))
            .order_by(MemoryNote.pinned.desc(), MemoryNote.importance.desc(), MemoryNote.updated_at.desc())
            .limit(limit * 2)
        )
        rows = list(db.execute(stmt).scalars().all())
        # also pull all pinned even if no keyword match (they're always-on context)
        pinned = list(
            db.execute(
                select(MemoryNote).where(MemoryNote.pinned.is_(True)).order_by(MemoryNote.updated_at.desc()).limit(6)
            ).scalars().all()
        )
        seen: set[str] = set()
        out: list[dict[str, Any]] = []
        for n in pinned + rows:
            if n.id in seen:
                continue
            seen.add(n.id)
            out.append(_note_to_dict(n))
            if len(out) >= limit:
                break
        return out


def retrieve_people(emails: Iterable[str], limit: int = 8) -> list[dict[str, Any]]:
    addrs = [e.strip().lower() for e in emails if e]
    if not addrs:
        return []
    with session_scope() as db:
        stmt = (
            select(Person)
            .where(Person.canonical_email.in_(addrs))
            .order_by(Person.importance.desc(), Person.updated_at.desc())
            .limit(limit)
        )
        rows = list(db.execute(stmt).scalars().all())
        seen_ids = {r.id for r in rows}
        if len(rows) < limit:
            more = db.execute(select(Person)).scalars().all()
            for p in more:
                if p.id in seen_ids:
                    continue
                if any(a in (p.aliases_json or []) for a in addrs):
                    rows.append(p)
                    seen_ids.add(p.id)
                    if len(rows) >= limit:
                        break
        return [_person_to_dict(p) for p in rows]


def retrieve_workflows(keywords: Iterable[str], limit: int = 4) -> list[dict[str, Any]]:
    terms = [k for k in keywords if k]
    if not terms:
        return []
    with session_scope() as db:
        clauses = []
        for term in terms:
            like = f"%{term}%"
            clauses.append(Workflow.name.ilike(like))
            clauses.append(Workflow.description.ilike(like))
        stmt = select(Workflow).where(or_(*clauses)).limit(limit)
        rows = db.execute(stmt).scalars().all()
        return [_workflow_to_dict(wf) for wf in rows]


_STOPWORDS: set[str] = {
    "the", "and", "for", "are", "with", "that", "this", "from", "you", "was", "but", "not", "has",
    "have", "had", "been", "will", "can", "could", "would", "should", "would", "about", "into", "their",
    "there", "they", "them", "your", "were", "what", "when", "where", "which", "while", "over", "very",
    "more", "than", "some", "such", "any", "out", "one", "two", "three", "day", "days", "week",
    "month", "year", "time", "yes", "no", "ok", "please", "thanks", "thank", "kevin", "hello", "hi",
    "regards", "best", "sincerely",
}
