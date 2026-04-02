"""Task-control MCP server.

Tools:
- `queue_task({title, rationale, skill_name?, input?, priority?, scheduled_for?, recurrence_cron?, auto_execute?, origin?})`
- `schedule_task({title, rationale, skill_name?, input?, scheduled_for, recurrence_cron?, auto_execute?})`
- `request_human_context({task_id, questions})`
- `update_monitor_state({task_id, monitor})`
- `mark_done({task_id, summary?})`

These are the primitives the chat and executor roles use to create/modify tasks. The state-machine
work happens in `app.worker.task_pump`; this server just writes rows.
"""

from __future__ import annotations

from typing import Any, Optional

from sqlalchemy import select

from app.agent import events
from app.db.engine import session_scope
from app.db.models import Task
from app.logging import get_logger
from app.side_effects import recorder as sfx
from app.utils.timeparse import now_utc, parse

log = get_logger("mcp.taskctl")


def _queue(
    *,
    title: str,
    rationale: str | None = None,
    skill_name: str | None = None,
    input_json: dict[str, Any] | None = None,
    priority: int = 3,
    scheduled_for: str | None = None,
    recurrence_cron: str | None = None,
    auto_execute: bool = False,
    origin: str = "chat",
    source_message_id: str | None = None,
) -> dict[str, Any]:
    state = "SCHEDULED" if scheduled_for else "PENDING"
    kind = "skill" if skill_name else "oneshot"
    if scheduled_for:
        kind = "scheduled"
    with session_scope() as db:
        t = Task(
            title=title,
            rationale=rationale,
            source_message_id=source_message_id,
            state=state,
            kind=kind,
            skill_name=skill_name,
            plan_json={},
            input_json=input_json or {},
            priority=priority,
            scheduled_for=parse(scheduled_for),
            recurrence_cron=recurrence_cron,
            next_run_at=parse(scheduled_for),
            auto_execute=auto_execute,
            origin=origin,
        )
        db.add(t)
        db.flush()
        tid = t.id
    events.publish("task.updated", {"task_id": tid, "state": state})
    sfx.emit(kind="task_scheduled", summary=title, payload={"task_id": tid, "state": state})
    return {"task_id": tid, "state": state}


def main() -> None:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore
    except ImportError as e:  # pragma: no cover
        raise RuntimeError("mcp package not installed") from e

    mcp = FastMCP("taskctl")

    @mcp.tool()
    def queue_task(
        title: str,
        rationale: str | None = None,
        skill_name: str | None = None,
        input_json: dict[str, Any] | None = None,
        priority: int = 3,
        auto_execute: bool = False,
        origin: str = "chat",
        source_message_id: str | None = None,
    ) -> dict[str, Any]:
        """Queue a new task in PENDING state (immediate planner run on next tick)."""
        return _queue(
            title=title,
            rationale=rationale,
            skill_name=skill_name,
            input_json=input_json,
            priority=priority,
            auto_execute=auto_execute,
            origin=origin,
            source_message_id=source_message_id,
        )

    @mcp.tool()
    def schedule_task(
        title: str,
        rationale: str | None = None,
        skill_name: str | None = None,
        input_json: dict[str, Any] | None = None,
        scheduled_for: str = "",
        recurrence_cron: str | None = None,
        auto_execute: bool = False,
        origin: str = "chat",
    ) -> dict[str, Any]:
        """Queue a task to run later. `scheduled_for` is ISO-8601; if omitted, uses next cron tick."""
        return _queue(
            title=title,
            rationale=rationale,
            skill_name=skill_name,
            input_json=input_json,
            scheduled_for=scheduled_for or None,
            recurrence_cron=recurrence_cron,
            auto_execute=auto_execute,
            origin=origin,
        )

    @mcp.tool()
    def request_human_context(task_id: str, questions: list[str]) -> dict[str, Any]:
        """Block the task pending answers from Kevin. Publishes an SSE event."""
        with session_scope() as db:
            t = db.get(Task, task_id)
            if not t:
                return {"ok": False, "error": "task missing"}
            t.state = "HUMAN_INPUT_REQUIRED"
            t.needs_context_json = list(questions)
            t.updated_at = now_utc()
        events.publish("task.updated", {"task_id": task_id, "state": "HUMAN_INPUT_REQUIRED"})
        return {"ok": True}

    @mcp.tool()
    def update_monitor_state(task_id: str, monitor: dict[str, Any]) -> dict[str, Any]:
        """Attach monitoring criteria (e.g. 'wait until reply from X')."""
        with session_scope() as db:
            t = db.get(Task, task_id)
            if not t:
                return {"ok": False, "error": "task missing"}
            t.monitor_json = monitor
            t.state = "MONITORING"
            t.updated_at = now_utc()
        events.publish("task.updated", {"task_id": task_id, "state": "MONITORING"})
        return {"ok": True}

    @mcp.tool()
    def mark_done(task_id: str, summary: str | None = None) -> dict[str, Any]:
        """Mark the task DONE. The Stop hook will run the memory_extractor."""
        with session_scope() as db:
            t = db.get(Task, task_id)
            if not t:
                return {"ok": False, "error": "task missing"}
            t.state = "DONE"
            if summary:
                t.rationale = (t.rationale or "") + ("\n— " + summary if t.rationale else summary)
            t.updated_at = now_utc()
        events.publish("task.updated", {"task_id": task_id, "state": "DONE"})
        return {"ok": True}

    mcp.run()


if __name__ == "__main__":  # pragma: no cover
    main()
