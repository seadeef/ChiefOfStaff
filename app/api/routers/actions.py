"""Actions router — the human-in-the-loop approval queue."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ...agent import approvals
from ..deps import AuthDep
from ..schemas import ActionApproveIn

router = APIRouter(prefix="/actions", tags=["actions"])


@router.get("/awaiting")
def awaiting(_auth: str = AuthDep) -> dict:
    return {"items": approvals.list_awaiting()}


@router.get("/auto-running")
def auto_running(_auth: str = AuthDep) -> dict:
    return {"items": approvals.list_auto_running()}


@router.post("/{action_id}/approve")
def approve(action_id: str, body: ActionApproveIn | None = None, _auth: str = AuthDep) -> dict:
    edited = body.payload if body else None
    row = approvals.resolve(action_id, approve=True, edited_payload=edited)
    if not row:
        raise HTTPException(status_code=404, detail="action not found or already resolved")
    return row


@router.post("/{action_id}/reject")
def reject(action_id: str, _auth: str = AuthDep) -> dict:
    row = approvals.resolve(action_id, approve=False)
    if not row:
        raise HTTPException(status_code=404, detail="action not found or already resolved")
    return row
