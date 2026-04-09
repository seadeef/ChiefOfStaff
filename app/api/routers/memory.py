"""Memory router — CRUD on notes / people / workflows."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from ...memory import store
from ..deps import AuthDep
from ..schemas import MemoryNoteIn, PersonIn, WorkflowIn

router = APIRouter(prefix="/memory", tags=["memory"])


# ─── notes ───────────────────────────────────────────────────────────────
@router.get("/notes")
def list_notes(
    query: str | None = None,
    pinned: bool | None = None,
    tag: str | None = None,
    limit: int = Query(default=50, ge=1, le=500),
    _auth: str = AuthDep,
) -> dict:
    return {"items": store.list_notes(query=query, pinned=pinned, tag=tag, limit=limit)}


@router.post("/notes")
def create_note(body: MemoryNoteIn, _auth: str = AuthDep) -> dict:
    return store.write_note(**body.model_dump())


@router.patch("/notes/{note_id}")
def update_note(note_id: str, patch: dict, _auth: str = AuthDep) -> dict:
    row = store.update_note(note_id, **(patch or {}))
    if not row:
        raise HTTPException(status_code=404, detail="note not found")
    return row


@router.delete("/notes/{note_id}")
def delete_note(note_id: str, _auth: str = AuthDep) -> dict:
    if not store.delete_note(note_id):
        raise HTTPException(status_code=404, detail="note not found")
    return {"ok": True}


# ─── people ──────────────────────────────────────────────────────────────
@router.get("/people")
def list_people(query: str | None = None, limit: int = Query(default=100, ge=1, le=500), _auth: str = AuthDep) -> dict:
    return {"items": store.list_people(query=query, limit=limit)}


@router.post("/people")
def upsert_person(body: PersonIn, _auth: str = AuthDep) -> dict:
    return store.upsert_person(**body.model_dump())


@router.get("/people/{pid}")
def get_person(pid: str, _auth: str = AuthDep) -> dict:
    p = store.get_person(pid)
    if not p:
        raise HTTPException(status_code=404, detail="person not found")
    return p


@router.delete("/people/{pid}")
def delete_person(pid: str, _auth: str = AuthDep) -> dict:
    if not store.delete_person(pid):
        raise HTTPException(status_code=404, detail="person not found")
    return {"ok": True}


# ─── workflows ──────────────────────────────────────────────────────────
@router.get("/workflows")
def list_workflows(limit: int = Query(default=50, ge=1, le=500), _auth: str = AuthDep) -> dict:
    return {"items": store.list_workflows(limit=limit)}


@router.post("/workflows")
def upsert_workflow(body: WorkflowIn, _auth: str = AuthDep) -> dict:
    return store.upsert_workflow(**body.model_dump())


@router.get("/workflows/{wid}")
def get_workflow(wid: str, _auth: str = AuthDep) -> dict:
    wf = store.get_workflow(wid)
    if not wf:
        raise HTTPException(status_code=404, detail="workflow not found")
    return wf


@router.delete("/workflows/{wid}")
def delete_workflow(wid: str, _auth: str = AuthDep) -> dict:
    if not store.delete_workflow(wid):
        raise HTTPException(status_code=404, detail="workflow not found")
    return {"ok": True}
