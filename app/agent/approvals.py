"""`canUseTool` approval gate.

Claude Agent SDK calls us before every tool invocation. We look up whether the tool is side-effectful
(via a simple allowlist), and if so either:

- Allow immediately when `task.auto_execute=True`, but record a `pending_action(state=auto_executed)`
  row for transparency in the frontend.
- Otherwise record a `pending_action(state=awaiting)` row, flip the task to `BLOCKED`, publish an
  SSE event, and deny the call (the agent will wait; the worker resumes the session after approval).

This module is imported by `app.agent.sdk.build_options()` which binds the closure-over-task to the
ClaudeAgentOptions `can_use_tool` callback.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import select

from ..db.engine import session_scope
from ..db.models import PendingAction, Task
from ..logging import get_logger
from ..utils.timeparse import now_utc
from . import events

log = get_logger(__name__)


SIDE_EFFECTFUL_TOOLS: set[str] = {
    # gmail
    "mcp__gmail__send_email",
    "mcp__gmail__create_draft",
    # gcal
    "mcp__gcal__create_event",
    "mcp__gcal__update_event",
    "mcp__gcal__delete_event",
    # gdrive
    "mcp__gdrive__create_doc",
    "mcp__gdrive__create_folder",
    "mcp__gdrive__upload_file",
    "mcp__gdrive__share_file",
    "mcp__gdrive__edit_doc",
    # slack
    "mcp__slack__post_message",
    "mcp__slack__post_dm",
    # imessage
    "mcp__imessage__send_imessage",
    # memory writes are deliberately NOT gated — the memory_extractor writes many notes
    # skill synthesis is gated separately via chat-confirm modal
}


def is_side_effectful(tool_name: str) -> bool:
    if tool_name in SIDE_EFFECTFUL_TOOLS:
        return True
    short = tool_name.split("__")[-1]
    return short in {
        "send_email", "create_draft", "create_event", "update_event", "delete_event",
        "create_doc", "create_folder", "upload_file", "share_file", "edit_doc",
        "post_message", "post_dm", "send_imessage",
    }


def _preview(tool_name: str, payload: dict[str, Any]) -> str:
    if "send_email" in tool_name or "create_draft" in tool_name:
        to = payload.get("to") or payload.get("recipients") or ""
        subj = payload.get("subject", "")
        body = (payload.get("body") or payload.get("text") or "")[:500]
        return f"Email to {to}\nSubject: {subj}\n\n{body}"
    if "create_event" in tool_name:
        return f"Event: {payload.get('summary','')} @ {payload.get('start','')} → {payload.get('end','')}"
    if "post_message" in tool_name or "post_dm" in tool_name:
        return f"Slack → {payload.get('channel') or payload.get('user')}: {payload.get('text','')[:300]}"
    if "send_imessage" in tool_name:
        return f"iMessage → {payload.get('to','')}: {payload.get('body','')[:300]}"
    if "create_doc" in tool_name or "create_folder" in tool_name:
        return f"GDrive create {payload.get('name','')}"
    return f"{tool_name} {str(payload)[:300]}"


def _publish(kind: str, task_id: str, action_id: str, payload: dict[str, Any]) -> None:
    events.publish(kind, {"task_id": task_id, "action_id": action_id, "payload": payload})


def intercept(task_id: str):
    """Return a `can_use_tool` coroutine bound to the given task id."""
    async def _callback(tool_name: str, input_data: dict[str, Any], context: Any | None = None):
        # context param is part of the SDK contract; we don't need it here.
        _ = context
        if not is_side_effectful(tool_name):
            return {"behavior": "allow", "updatedInput": input_data}

        with session_scope() as db:
            task = db.get(Task, task_id)
            if task is None:
                log.warning("approval callback: task %s vanished", task_id)
                return {"behavior": "deny", "message": "task missing"}
            auto = bool(task.auto_execute)
            action = PendingAction(
                task_id=task_id,
                tool_name=tool_name,
                payload_json=input_data,
                preview_text=_preview(tool_name, input_data),
                state="auto_executed" if auto else "awaiting",
                auto_executed=auto,
                resolved_at=now_utc() if auto else None,
            )
            db.add(action)
            db.flush()
            action_id = action.id
            if auto:
                kind = "action.auto_executed"
            else:
                task.state = "BLOCKED"
                task.updated_at = now_utc()
                kind = "action.awaiting"

        _publish(kind, task_id, action_id, {"tool": tool_name, "preview": _preview(tool_name, input_data)})

        if auto:
            return {"behavior": "allow", "updatedInput": input_data}
        return {
            "behavior": "deny",
            "message": "Queued for human approval.",
        }

    return _callback


def approved_payload_for(action_id: str) -> dict[str, Any] | None:
    """After the user approves an action, the executor resume pulls the (possibly edited) payload
    from here and re-invokes the tool."""
    with session_scope() as db:
        row = db.get(PendingAction, action_id)
        if row is None or row.state != "approved":
            return None
        return dict(row.payload_json or {})


def list_awaiting(limit: int = 100) -> list[dict[str, Any]]:
    with session_scope() as db:
        rows = (
            db.execute(
                select(PendingAction)
                .where(PendingAction.state == "awaiting")
                .order_by(PendingAction.created_at.desc())
                .limit(limit)
            )
            .scalars()
            .all()
        )
        return [_to_dict(r) for r in rows]


def list_auto_running(since_minutes: int = 30, limit: int = 100) -> list[dict[str, Any]]:
    from datetime import timedelta

    cutoff = now_utc() - timedelta(minutes=since_minutes)
    with session_scope() as db:
        rows = (
            db.execute(
                select(PendingAction)
                .where(PendingAction.state == "auto_executed")
                .where(PendingAction.resolved_at >= cutoff)
                .order_by(PendingAction.resolved_at.desc())
                .limit(limit)
            )
            .scalars()
            .all()
        )
        return [_to_dict(r) for r in rows]


def resolve(action_id: str, *, approve: bool, edited_payload: dict[str, Any] | None = None) -> dict[str, Any] | None:
    with session_scope() as db:
        row = db.get(PendingAction, action_id)
        if row is None or row.state not in ("awaiting",):
            return None
        if approve:
            if edited_payload is not None:
                row.payload_json = edited_payload
            row.state = "approved"
        else:
            row.state = "rejected"
        row.resolved_at = now_utc()
        db.flush()
        return _to_dict(row)


def mark_executed(action_id: str, output: dict[str, Any] | None = None) -> None:
    with session_scope() as db:
        row = db.get(PendingAction, action_id)
        if row is None:
            return
        row.state = "executed"
        if output is not None:
            payload = dict(row.payload_json or {})
            payload["_output"] = output
            row.payload_json = payload
        row.resolved_at = now_utc()


def _to_dict(r: PendingAction) -> dict[str, Any]:
    return {
        "id": r.id,
        "task_id": r.task_id,
        "step_id": r.step_id,
        "tool_name": r.tool_name,
        "payload": r.payload_json or {},
        "preview_text": r.preview_text,
        "state": r.state,
        "auto_executed": bool(r.auto_executed),
        "resolved_at": r.resolved_at.isoformat() if r.resolved_at else None,
        "created_at": r.created_at.isoformat() if r.created_at else None,
    }
