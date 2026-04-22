"""Approval gate: canUseTool returns allow/deny based on task.auto_execute."""

from __future__ import annotations

import asyncio


def _make_task(auto_execute: bool) -> str:
    from app.db.engine import session_scope
    from app.db.models import Task

    with session_scope() as db:
        t = Task(
            title="t",
            rationale="r",
            state="RUNNING",
            kind="oneshot",
            auto_execute=auto_execute,
        )
        db.add(t)
        db.flush()
        return t.id


def test_deny_when_manual_approval(db_tempfile):
    from app.agent import approvals
    from app.db.engine import session_scope
    from app.db.models import PendingAction, Task

    task_id = _make_task(auto_execute=False)
    cb = approvals.intercept(task_id)
    result = asyncio.run(
        cb("mcp__gmail__send_email", {"to": ["a@b.com"], "subject": "s", "body": "b"}, None)
    )
    assert result["behavior"] == "deny"
    with session_scope() as db:
        pa = db.query(PendingAction).filter(PendingAction.task_id == task_id).one()
        assert pa.state == "awaiting"
        pa_id = pa.id
        t = db.get(Task, task_id)
        assert t.state == "BLOCKED"

    # approve
    approved = approvals.resolve(pa_id, approve=True, edited_payload={"to": ["edited@x"], "subject": "s", "body": "b"})
    assert approved is not None and approved["state"] == "approved"
    payload = approvals.approved_payload_for(pa_id)
    assert payload is not None
    assert payload["to"] == ["edited@x"]


def test_allow_when_auto_execute(db_tempfile):
    from app.agent import approvals
    from app.db.engine import session_scope
    from app.db.models import PendingAction

    task_id = _make_task(auto_execute=True)
    cb = approvals.intercept(task_id)
    result = asyncio.run(
        cb("mcp__imessage__send_imessage", {"to": "+15551234567", "body": "hi"}, None)
    )
    assert result["behavior"] == "allow"
    with session_scope() as db:
        pa = db.query(PendingAction).filter(PendingAction.task_id == task_id).one()
        assert pa.state == "auto_executed"
        assert pa.auto_executed is True


def test_non_sideeffect_allows_without_record(db_tempfile):
    from app.agent import approvals
    from app.db.engine import session_scope
    from app.db.models import PendingAction

    task_id = _make_task(auto_execute=False)
    cb = approvals.intercept(task_id)
    result = asyncio.run(cb("mcp__rag__rag_query", {"q": "hello"}, None))
    assert result["behavior"] == "allow"
    with session_scope() as db:
        assert db.query(PendingAction).filter(PendingAction.task_id == task_id).count() == 0
