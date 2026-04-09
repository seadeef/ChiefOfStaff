"""Tasks router — list / get / create / patch / cancel / run-now / provide-context."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from ...agent import events
from ...db.models import PendingAction, Task
from ...utils.timeparse import now_utc, parse
from ..deps import AuthDep, DbDep
from ..schemas import TaskCreateIn, TaskPatchIn

router = APIRouter(prefix="/tasks", tags=["tasks"])


STATE_GROUPS: dict[str, list[str]] = {
    "upcoming": ["SCHEDULED"],
    "review": ["PENDING", "HUMAN_INPUT_REQUIRED", "BLOCKED"],
    "running": ["READY", "RUNNING", "MONITORING"],
    "done": ["DONE", "CANCELLED", "FAILED"],
}


def _to_dict(t: Task) -> dict[str, Any]:
    return {
        "id": t.id,
        "title": t.title,
        "rationale": t.rationale,
        "state": t.state,
        "kind": t.kind,
        "skill_name": t.skill_name,
        "plan": t.plan_json or {},
        "input": t.input_json or {},
        "priority": t.priority,
        "order_index": t.order_index,
        "scheduled_for": t.scheduled_for.isoformat() if t.scheduled_for else None,
        "recurrence_cron": t.recurrence_cron,
        "next_run_at": t.next_run_at.isoformat() if t.next_run_at else None,
        "deadline": t.deadline.isoformat() if t.deadline else None,
        "needs_context": list(t.needs_context_json or []),
        "context_answers": dict(t.context_answers_json or {}),
        "monitor": dict(t.monitor_json or {}),
        "auto_execute": bool(t.auto_execute),
        "origin": t.origin,
        "source_message_id": t.source_message_id,
        "error": t.error,
        "created_at": t.created_at.isoformat() if t.created_at else None,
        "updated_at": t.updated_at.isoformat() if t.updated_at else None,
    }


@router.get("")
def list_tasks(
    state: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    db: Session = DbDep,
    _auth: str = AuthDep,
) -> dict[str, Any]:
    states: list[str] | None = None
    if state:
        if state in STATE_GROUPS:
            states = STATE_GROUPS[state]
        else:
            states = [state]
    stmt = select(Task).order_by(desc(Task.updated_at))
    if states:
        stmt = stmt.where(Task.state.in_(states))
    rows = db.execute(stmt.limit(limit)).scalars().all()
    return {"items": [_to_dict(r) for r in rows]}


@router.get("/sections")
def sections(db: Session = DbDep, _auth: str = AuthDep) -> dict[str, Any]:
    """Bundle what TasksPage needs in one call: auto_running, review, upcoming, recent."""
    out: dict[str, Any] = {}
    for section, states in STATE_GROUPS.items():
        rows = db.execute(
            select(Task).where(Task.state.in_(states)).order_by(desc(Task.updated_at)).limit(50)
        ).scalars().all()
        out[section] = [_to_dict(r) for r in rows]
    auto = db.execute(
        select(Task).where(Task.state == "RUNNING", Task.auto_execute.is_(True)).limit(20)
    ).scalars().all()
    out["auto_running"] = [_to_dict(r) for r in auto]
    return out


@router.get("/{task_id}")
def get_task(task_id: str, db: Session = DbDep, _auth: str = AuthDep) -> dict[str, Any]:
    t = db.get(Task, task_id)
    if not t:
        raise HTTPException(status_code=404, detail="task not found")
    return _to_dict(t)


@router.post("")
def create_task(body: TaskCreateIn, db: Session = DbDep, _auth: str = AuthDep) -> dict[str, Any]:
    state = "SCHEDULED" if body.scheduled_for else "PENDING"
    t = Task(
        title=body.title,
        rationale=body.rationale,
        state=state,
        kind="scheduled" if body.scheduled_for else ("skill" if body.skill_name else "oneshot"),
        skill_name=body.skill_name,
        input_json=body.input_json,
        priority=body.priority,
        scheduled_for=parse(body.scheduled_for) if body.scheduled_for else None,
        recurrence_cron=body.recurrence_cron,
        next_run_at=parse(body.scheduled_for) if body.scheduled_for else None,
        auto_execute=body.auto_execute,
        origin=body.origin,
        source_message_id=body.source_message_id,
    )
    db.add(t)
    db.flush()
    db.refresh(t)
    events.publish("task.updated", {"task_id": t.id, "state": t.state})
    return _to_dict(t)


@router.patch("/{task_id}")
def patch_task(task_id: str, body: TaskPatchIn, db: Session = DbDep, _auth: str = AuthDep) -> dict[str, Any]:
    t = db.get(Task, task_id)
    if not t:
        raise HTTPException(status_code=404, detail="task not found")
    data = body.model_dump(exclude_unset=True)
    for k in ("title", "rationale", "priority", "order_index", "recurrence_cron", "auto_execute", "state"):
        if k in data:
            setattr(t, k, data[k])
    if "scheduled_for" in data:
        t.scheduled_for = parse(data["scheduled_for"])
        t.next_run_at = t.scheduled_for
    if "context_answers_json" in data:
        t.context_answers_json = data["context_answers_json"]
        # if we were waiting on context, unblock
        if t.state == "HUMAN_INPUT_REQUIRED":
            t.state = "PENDING"
    t.updated_at = now_utc()
    db.flush()
    db.refresh(t)
    events.publish("task.updated", {"task_id": t.id, "state": t.state})
    return _to_dict(t)


@router.delete("/{task_id}")
def delete_task(task_id: str, db: Session = DbDep, _auth: str = AuthDep) -> dict[str, Any]:
    t = db.get(Task, task_id)
    if not t:
        raise HTTPException(status_code=404, detail="task not found")
    db.delete(t)
    events.publish("task.updated", {"task_id": task_id, "state": "DELETED"})
    return {"ok": True}


@router.post("/{task_id}/start")
def start_task(task_id: str, db: Session = DbDep, _auth: str = AuthDep) -> dict[str, Any]:
    t = db.get(Task, task_id)
    if not t:
        raise HTTPException(status_code=404, detail="task not found")
    if t.state in ("PENDING", "SCHEDULED"):
        t.state = "READY"
        t.next_run_at = now_utc()
        t.updated_at = now_utc()
    events.publish("task.updated", {"task_id": task_id, "state": t.state})
    return _to_dict(t)


@router.post("/{task_id}/cancel")
def cancel_task(task_id: str, db: Session = DbDep, _auth: str = AuthDep) -> dict[str, Any]:
    t = db.get(Task, task_id)
    if not t:
        raise HTTPException(status_code=404, detail="task not found")
    t.state = "CANCELLED"
    t.updated_at = now_utc()
    events.publish("task.updated", {"task_id": task_id, "state": "CANCELLED"})
    return _to_dict(t)


@router.post("/{task_id}/run-now")
def run_now(task_id: str, db: Session = DbDep, _auth: str = AuthDep) -> dict[str, Any]:
    t = db.get(Task, task_id)
    if not t:
        raise HTTPException(status_code=404, detail="task not found")
    t.state = "READY"
    t.next_run_at = now_utc()
    t.updated_at = now_utc()
    events.publish("task.updated", {"task_id": task_id, "state": "READY"})
    return _to_dict(t)


@router.post("/{task_id}/provide-context")
def provide_context(
    task_id: str,
    answers: dict[str, Any],
    db: Session = DbDep,
    _auth: str = AuthDep,
) -> dict[str, Any]:
    t = db.get(Task, task_id)
    if not t:
        raise HTTPException(status_code=404, detail="task not found")
    t.context_answers_json = answers
    if t.state == "HUMAN_INPUT_REQUIRED":
        t.state = "PENDING"
    t.updated_at = now_utc()
    events.publish("task.updated", {"task_id": task_id, "state": t.state})
    return _to_dict(t)
