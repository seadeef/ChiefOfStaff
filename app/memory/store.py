"""Structured-memory CRUD on top of the ORM.

Kept separate from the `Session` boilerplate in callers: the MCP memory server, the
memory_extractor agent, and the frontend memory page all go through these functions.

Every write also opportunistically pushes a mirror copy into RAG so memory is semantically queryable
alongside everything else we've ingested.
"""

from __future__ import annotations

from typing import Any, Iterable, Optional

from sqlalchemy import or_, select

from ..db.engine import session_scope
from ..db.models import MemoryNote, Person, Workflow
from ..logging import get_logger
from ..rag.store import get_store
from ..utils.timeparse import now_utc

log = get_logger(__name__)


# ─── memory notes ────────────────────────────────────────────────────────
def write_note(
    *,
    topic: str,
    content: str,
    tags: Iterable[str] | None = None,
    related_person_ids: Iterable[str] | None = None,
    source_task_id: Optional[str] = None,
    source_message_id: Optional[str] = None,
    pinned: bool = False,
    importance: int = 2,
) -> dict[str, Any]:
    with session_scope() as db:
        note = MemoryNote(
            topic=topic,
            content=content,
            tags_json=list(tags or []),
            related_person_ids_json=list(related_person_ids or []),
            source_task_id=source_task_id,
            source_message_id=source_message_id,
            pinned=pinned,
            importance=importance,
        )
        db.add(note)
        db.flush()
        payload = _note_to_dict(note)

    try:
        get_store().add_text(
            text=f"# {topic}\n\n{content}",
            source="memory",
            source_ref=payload["id"],
            extra_metadata={"memory_id": payload["id"], "pinned": pinned, "importance": importance},
        )
    except Exception as e:  # pragma: no cover — RAG may be cold / missing embeddings model
        log.warning("rag mirror for memory %s skipped: %s", payload["id"], e)
    return payload


def update_note(note_id: str, **fields: Any) -> Optional[dict[str, Any]]:
    with session_scope() as db:
        note = db.get(MemoryNote, note_id)
        if not note:
            return None
        for k, v in fields.items():
            if hasattr(note, k):
                setattr(note, k, v)
        note.updated_at = now_utc()
        db.flush()
        return _note_to_dict(note)


def delete_note(note_id: str) -> bool:
    with session_scope() as db:
        note = db.get(MemoryNote, note_id)
        if not note:
            return False
        db.delete(note)
        return True


def list_notes(
    *,
    query: str | None = None,
    pinned: Optional[bool] = None,
    tag: Optional[str] = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    with session_scope() as db:
        stmt = select(MemoryNote).order_by(MemoryNote.pinned.desc(), MemoryNote.importance.desc(), MemoryNote.updated_at.desc())
        if query:
            like = f"%{query}%"
            stmt = stmt.where(or_(MemoryNote.topic.ilike(like), MemoryNote.content.ilike(like)))
        if pinned is not None:
            stmt = stmt.where(MemoryNote.pinned.is_(pinned))
        rows = db.execute(stmt.limit(limit)).scalars().all()
        out = [_note_to_dict(n) for n in rows]
    if tag:
        out = [n for n in out if tag in n.get("tags", [])]
    return out


def get_note(note_id: str) -> Optional[dict[str, Any]]:
    with session_scope() as db:
        n = db.get(MemoryNote, note_id)
        return _note_to_dict(n) if n else None


def _note_to_dict(n: MemoryNote) -> dict[str, Any]:
    return {
        "id": n.id,
        "topic": n.topic,
        "content": n.content,
        "tags": list(n.tags_json or []),
        "related_person_ids": list(n.related_person_ids_json or []),
        "source_task_id": n.source_task_id,
        "source_message_id": n.source_message_id,
        "pinned": bool(n.pinned),
        "importance": n.importance,
        "created_at": n.created_at.isoformat() if n.created_at else None,
        "updated_at": n.updated_at.isoformat() if n.updated_at else None,
    }


# ─── people ──────────────────────────────────────────────────────────────
def upsert_person(
    *,
    canonical_email: str,
    aliases: Iterable[str] | None = None,
    display_name: Optional[str] = None,
    role: Optional[str] = None,
    org: Optional[str] = None,
    notes: Optional[str] = None,
    importance: int | None = None,
) -> dict[str, Any]:
    email = canonical_email.strip().lower()
    with session_scope() as db:
        person = db.execute(select(Person).where(Person.canonical_email == email)).scalars().first()
        if not person:
            person = Person(
                canonical_email=email,
                aliases_json=list(aliases or []),
                display_name=display_name,
                role=role,
                org=org,
                notes=notes,
                importance=importance if importance is not None else 2,
            )
            db.add(person)
        else:
            if aliases is not None:
                merged = set(person.aliases_json or []) | set(aliases)
                person.aliases_json = sorted(merged)
            if display_name is not None:
                person.display_name = display_name
            if role is not None:
                person.role = role
            if org is not None:
                person.org = org
            if notes is not None:
                person.notes = notes
            if importance is not None:
                person.importance = importance
            person.updated_at = now_utc()
        db.flush()
        return _person_to_dict(person)


def get_person(email_or_id: str) -> Optional[dict[str, Any]]:
    with session_scope() as db:
        email = email_or_id.strip().lower()
        stmt = select(Person).where(or_(Person.canonical_email == email, Person.id == email_or_id))
        p = db.execute(stmt).scalars().first()
        if p:
            return _person_to_dict(p)
        # alias lookup (JSON contains)
        candidates = db.execute(select(Person)).scalars().all()
        for p in candidates:
            if email in (p.aliases_json or []):
                return _person_to_dict(p)
        return None


def list_people(*, query: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
    with session_scope() as db:
        stmt = select(Person).order_by(Person.importance.desc(), Person.updated_at.desc())
        if query:
            like = f"%{query}%"
            stmt = stmt.where(
                or_(
                    Person.canonical_email.ilike(like),
                    Person.display_name.ilike(like),
                    Person.role.ilike(like),
                    Person.org.ilike(like),
                )
            )
        return [_person_to_dict(p) for p in db.execute(stmt.limit(limit)).scalars().all()]


def delete_person(person_id: str) -> bool:
    with session_scope() as db:
        p = db.get(Person, person_id)
        if not p:
            return False
        db.delete(p)
        return True


def _person_to_dict(p: Person) -> dict[str, Any]:
    return {
        "id": p.id,
        "canonical_email": p.canonical_email,
        "aliases": list(p.aliases_json or []),
        "display_name": p.display_name,
        "role": p.role,
        "org": p.org,
        "notes": p.notes,
        "importance": p.importance,
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "updated_at": p.updated_at.isoformat() if p.updated_at else None,
    }


# ─── workflows ───────────────────────────────────────────────────────────
def upsert_workflow(
    *,
    name: str,
    description: Optional[str] = None,
    trigger_hints: Iterable[str] | None = None,
    steps: Iterable[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    with session_scope() as db:
        wf = db.execute(select(Workflow).where(Workflow.name == name)).scalars().first()
        if not wf:
            wf = Workflow(
                name=name,
                description=description,
                trigger_hints_json=list(trigger_hints or []),
                steps_json=list(steps or []),
            )
            db.add(wf)
        else:
            if description is not None:
                wf.description = description
            if trigger_hints is not None:
                wf.trigger_hints_json = list(trigger_hints)
            if steps is not None:
                wf.steps_json = list(steps)
            wf.updated_at = now_utc()
        db.flush()
        return _workflow_to_dict(wf)


def list_workflows(limit: int = 50) -> list[dict[str, Any]]:
    with session_scope() as db:
        rows = db.execute(select(Workflow).order_by(Workflow.updated_at.desc()).limit(limit)).scalars().all()
        return [_workflow_to_dict(wf) for wf in rows]


def get_workflow(name_or_id: str) -> Optional[dict[str, Any]]:
    with session_scope() as db:
        wf = db.execute(select(Workflow).where(or_(Workflow.name == name_or_id, Workflow.id == name_or_id))).scalars().first()
        return _workflow_to_dict(wf) if wf else None


def delete_workflow(workflow_id: str) -> bool:
    with session_scope() as db:
        wf = db.get(Workflow, workflow_id)
        if not wf:
            return False
        db.delete(wf)
        return True


def record_workflow_outcome(name: str, success: bool) -> None:
    with session_scope() as db:
        wf = db.execute(select(Workflow).where(Workflow.name == name)).scalars().first()
        if not wf:
            return
        if success:
            wf.success_count = (wf.success_count or 0) + 1
        else:
            wf.failure_count = (wf.failure_count or 0) + 1


def _workflow_to_dict(wf: Workflow) -> dict[str, Any]:
    return {
        "id": wf.id,
        "name": wf.name,
        "description": wf.description,
        "trigger_hints": list(wf.trigger_hints_json or []),
        "steps": list(wf.steps_json or []),
        "success_count": wf.success_count,
        "failure_count": wf.failure_count,
        "created_at": wf.created_at.isoformat() if wf.created_at else None,
        "updated_at": wf.updated_at.isoformat() if wf.updated_at else None,
    }
