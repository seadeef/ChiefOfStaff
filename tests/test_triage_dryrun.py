"""Triage pass with a stubbed `run_triage` — verifies the task-pump writes a Task row."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone


def test_triage_creates_task(db_tempfile, monkeypatch):
    from app.agent import triage as triage_mod
    from app.agent.schemas import TriageResult
    from app.db.engine import session_scope
    from app.db.models import IngestedMessage, Task
    from app.worker import task_pump

    async def fake_triage(_msg):
        return TriageResult(
            decision="create_task",
            reason="test",
            priority=3,
            task_title="X",
            task_rationale="Y",
        )

    monkeypatch.setattr(triage_mod, "run_triage", fake_triage)
    # task_pump imports run_triage by name from triage_mod; patch the re-export too
    monkeypatch.setattr(task_pump, "run_triage", fake_triage)

    with session_scope() as db:
        msg = IngestedMessage(
            source="gmail_live",
            source_id="tri-1",
            thread_key="t",
            sender="p@example.com",
            sender_display="P",
            recipients_json=["kevin@drymail.com"],
            subject="Subj",
            body_text="body",
            received_at=datetime.now(timezone.utc),
            triage_state="pending",
        )
        db.add(msg)
        db.flush()
        msg_id = msg.id

    asyncio.run(task_pump._triage_pass(batch=5))

    with session_scope() as db:
        m = db.get(IngestedMessage, msg_id)
        assert m is not None
        assert m.triage_state == "task_created"
        tasks = db.query(Task).filter(Task.source_message_id == msg_id).all()
        assert len(tasks) == 1
        assert tasks[0].title == "X"
        assert tasks[0].rationale == "Y"
        assert tasks[0].state == "PENDING"
