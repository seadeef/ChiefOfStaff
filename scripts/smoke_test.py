#!/usr/bin/env python3
"""End-to-end smoke harness. Kevin runs this himself — it's not automatic.

What it does (all local, no network, no real LLM):
- Ensures the db + skills are initialized.
- Monkeypatches `app.agent.triage.run_triage` to a deterministic stub so nothing calls Claude.
- Inserts a fake `ingested_message` and runs ONE pass of `task_pump._triage_pass`.
- Prints the created task. Approves any `pending_action` that appears. Prints side_effects.

Use as a sanity check that the wiring (db, triage, approvals, side-effects) runs end-to-end.
"""

from __future__ import annotations

import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.agent import approvals, triage  # noqa: E402
from app.agent.schemas import TriageResult  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.db.engine import session_scope  # noqa: E402
from app.db.migrations import init_db  # noqa: E402
from app.db.models import IngestedMessage, PendingAction, Task  # noqa: E402
from app.db.seed import seed_all  # noqa: E402
from app.logging import get_logger, setup_logging  # noqa: E402
from app.side_effects import recorder as sfx  # noqa: E402
from app.worker import task_pump  # noqa: E402


async def _fake_triage(_msg):
    return TriageResult(
        decision="create_task",
        reason="stub: looks actionable",
        priority=3,
        task_title="Reply to stub message",
        task_rationale="smoke test stub",
        needs_context=[],
    )


def main() -> int:
    setup_logging("INFO")
    log = get_logger("smoke")
    get_settings().ensure_dirs()
    init_db()
    seed_all()

    triage.run_triage = _fake_triage  # type: ignore[assignment]

    with session_scope() as db:
        msg = IngestedMessage(
            source="gmail_live",
            source_id=f"smoke-{int(datetime.now(timezone.utc).timestamp())}",
            thread_key="smoke-thread",
            sender="alex@example.com",
            sender_display="Alex Example",
            recipients_json=[get_settings().user_email],
            subject="Smoke test inbound",
            body_text="please confirm you received the stub",
            received_at=datetime.now(timezone.utc),
            triage_state="pending",
        )
        db.add(msg)
        db.flush()
        msg_id = msg.id

    log.info("inserted message %s", msg_id)

    asyncio.run(task_pump._triage_pass(batch=5))

    with session_scope() as db:
        tasks = db.query(Task).filter(Task.source_message_id == msg_id).all()
        for t in tasks:
            log.info("task %s state=%s title=%r", t.id, t.state, t.title)

    # simulate approving any awaiting action (there shouldn't be any yet, but the flow is here)
    for row in approvals.list_awaiting():
        approvals.resolve(row["id"], approve=True)
        log.info("approved action %s", row["id"])

    sfx.emit(
        kind="memory_written",
        summary="smoke marker — the log line proves side_effects works",
        reversible=False,
        payload={"marker": "smoke"},
    )
    effects = sfx.list_effects(limit=3)
    log.info("side_effects tail:")
    for e in effects:
        log.info("  %s — %s @ %s", e["kind"], e["summary"], e["occurred_at"])

    with session_scope() as db:
        pa = db.query(PendingAction).all()
        log.info("pending_action total=%d", len(pa))

    log.info("smoke done; inspect data/app.db with `sqlite3 data/app.db`")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
