"""Side-effects router — listing + undo."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ...side_effects import recorder, undo as undo_mod
from ..deps import AuthDep

router = APIRouter(prefix="/side-effects", tags=["side_effects"])


@router.get("")
def list_effects(
    kind: str | None = None,
    task_id: str | None = None,
    since: str | None = None,
    limit: int = 100,
    _auth: str = AuthDep,
) -> dict:
    return {"items": recorder.list_effects(kind=kind, task_id=task_id, since=since, limit=limit)}


@router.get("/{sfx_id}")
def get(sfx_id: str, _auth: str = AuthDep) -> dict:
    row = recorder.get(sfx_id)
    if not row:
        raise HTTPException(status_code=404, detail="side effect not found")
    return row


@router.post("/{sfx_id}/undo")
def undo(sfx_id: str, _auth: str = AuthDep) -> dict:
    try:
        return undo_mod.undo(sfx_id)
    except LookupError:
        raise HTTPException(status_code=404, detail="side effect not found")
    except undo_mod.UndoNotSupported as e:
        raise HTTPException(status_code=400, detail=str(e))
