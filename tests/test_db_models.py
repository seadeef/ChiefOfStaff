"""ORM sanity — insert a few rows end-to-end and exercise the FKs + cascades."""

from __future__ import annotations

from datetime import datetime, timezone


def test_ingest_task_cascade(db_tempfile):
    from app.db.engine import session_scope
    from app.db.models import IngestedMessage, PendingAction, Task, User

    with session_scope() as db:
        user = db.query(User).first()
        assert user is not None and user.email

        msg = IngestedMessage(
            source="gmail_live",
            source_id="abc123",
            thread_key="t1",
            sender="alex@example.com",
            sender_display="Alex",
            recipients_json=[user.email],
            subject="Hello",
            body_text="body",
            received_at=datetime.now(timezone.utc),
            triage_state="pending",
        )
        db.add(msg)
        db.flush()

        task = Task(
            title="Reply to Alex",
            rationale="sanity",
            state="PENDING",
            kind="oneshot",
            source_message_id=msg.id,
            input_json={"x": 1},
            priority=3,
        )
        db.add(task)
        db.flush()
        task_id = task.id

        pa = PendingAction(
            task_id=task.id,
            tool_name="mcp__gmail__send_email",
            payload_json={"to": "alex@example.com"},
            state="awaiting",
        )
        db.add(pa)
        db.flush()

    # eager-load works
    with session_scope() as db:
        t = db.get(Task, task_id)
        assert t is not None
        assert t.source_message is not None
        assert t.source_message.subject == "Hello"
        assert len(t.pending_actions) == 1

    # cascade on delete
    with session_scope() as db:
        t = db.get(Task, task_id)
        db.delete(t)

    with session_scope() as db:
        assert db.get(Task, task_id) is None
        remaining = db.query(PendingAction).filter(PendingAction.task_id == task_id).all()
        assert remaining == []
