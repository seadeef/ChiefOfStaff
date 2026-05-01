"""Task-state-machine driver.

Called every `APP_TASK_PUMP_SECONDS` by the scheduler. On each tick:

1. Triage up to N `ingested_message` rows whose `triage_state='pending'`.
2. Pull up to M tasks in each actionable state and advance them:
   - PENDING → planner → READY or HUMAN_INPUT_REQUIRED.
   - SCHEDULED with `next_run_at <= now` → READY.
   - READY → executor (fresh) → RUNNING (then DONE / BLOCKED via tool callbacks).
   - BLOCKED with any `pending_action(state=approved)` → resume executor.
   - MONITORING with satisfied condition → resume executor.

We only run ONE task at a time across the worker (simpler; single-user usage).
"""

from __future__ import annotations

import asyncio
import traceback
from datetime import timedelta
from typing import Any

from sqlalchemy import select

from ..agent import events
from ..agent._runner import RateLimitError
from ..agent.executor import resume_executor, run_executor
from ..agent.memory_extractor import run_memory_extractor
from ..agent.planner import run_planner
from ..agent.triage import run_triage
from ..config import get_settings
from ..db.engine import session_scope
from ..db.models import IngestedMessage, PendingAction, Task
from ..logging import get_logger
from ..memory import store as mem_store
from ..side_effects import recorder as sfx
from ..utils.timeparse import now_utc
from .recurrence import compute_next_run

log = get_logger(__name__)

_running_task_lock = asyncio.Lock()

# When triage hits a 429, pause all agent calls until this monotonic-time deadline.
_rate_limit_cooldown_until: float = 0.0
_RATE_LIMIT_BACKOFF_SECONDS = 60.0


async def tick() -> dict[str, Any]:
    if not get_settings().auto_agent:
        return {"triaged": 0, "advanced": 0, "auto_agent": False}
    if _rate_limit_cooling_down():
        log.debug("tick: skipping (rate-limit cooldown for %.0fs more)", _rate_limit_cooldown_until - asyncio.get_event_loop().time())
        return {"triaged": 0, "advanced": 0, "cooldown": True}
    triaged = await _triage_pass(batch=10)
    advanced = await _advance_tasks(batch=5)
    return {"triaged": triaged, "advanced": advanced}


def _rate_limit_cooling_down() -> bool:
    return _rate_limit_cooldown_until > asyncio.get_event_loop().time()


def _trigger_rate_limit_cooldown() -> None:
    global _rate_limit_cooldown_until
    _rate_limit_cooldown_until = asyncio.get_event_loop().time() + _RATE_LIMIT_BACKOFF_SECONDS
    log.warning("rate-limit cooldown engaged for %ds", int(_RATE_LIMIT_BACKOFF_SECONDS))


# ─── triage pass ─────────────────────────────────────────────────────────
async def _triage_pass(batch: int = 10) -> int:
    """Triage pending messages one at a time.

    We deliberately flip `triage_state` to `in_progress` PER-MESSAGE (just before run_triage)
    rather than for the whole batch up front. That way a 429 partway through leaves the
    unprocessed messages still in `pending` so the next tick (after cooldown) picks them up.
    """
    with session_scope() as db:
        rows = (
            db.execute(
                select(IngestedMessage)
                .where(IngestedMessage.triage_state == "pending")
                .order_by(IngestedMessage.received_at.asc())
                .limit(batch)
            )
            .scalars()
            .all()
        )
        messages = [_msg_to_dict(r) for r in rows]

    count = 0
    for msg in messages:
        # Claim this one (pending → in_progress) atomically.
        with session_scope() as db:
            m = db.get(IngestedMessage, msg["id"])
            if not m or m.triage_state != "pending":
                continue
            m.triage_state = "in_progress"
        try:
            result = await run_triage(msg)
            _apply_triage(msg, result)
            count += 1
        except RateLimitError as e:
            log.warning("triage rate-limited on msg %s; reverting to pending and pausing pass", msg["id"])
            with session_scope() as db:
                m = db.get(IngestedMessage, msg["id"])
                if m and m.triage_state == "in_progress":
                    m.triage_state = "pending"
            _trigger_rate_limit_cooldown()
            break  # don't burn more calls into the rate-limit window
        except Exception as e:  # pragma: no cover
            log.exception("triage failed for msg %s: %s", msg["id"], e)
            with session_scope() as db:
                m = db.get(IngestedMessage, msg["id"])
                if m:
                    m.triage_state = "failed"
                    m.triage_at = now_utc()
    return count


def _apply_triage(msg: dict[str, Any], result) -> None:
    with session_scope() as db:
        m = db.get(IngestedMessage, msg["id"])
        if m is None:
            return
        m.triage_at = now_utc()
        if result.decision == "skip":
            m.triage_state = "skipped"
            return
        # create_task / auto_reply / schedule / escalate all generate a task
        state = "SCHEDULED" if result.decision == "schedule" else "PENDING"
        t = Task(
            title=result.task_title or (msg.get("subject") or "New message"),
            rationale=result.task_rationale or result.reason,
            source_message_id=m.id,
            state=state,
            kind="oneshot",
            skill_name=result.suggested_skill,
            plan_json={},
            input_json={"triage_reason": result.reason},
            priority=result.priority,
            needs_context_json=list(result.needs_context or []),
            auto_execute=bool(result.auto_execute_suggestion),
            origin="triage",
        )
        if result.decision == "escalate":
            t.priority = max(t.priority, 4)
        db.add(t)
        db.flush()
        m.triage_state = "task_created" if result.decision != "auto_reply" else "replied"
        events.publish("task.updated", {"task_id": t.id, "state": state})
        if result.decision == "auto_reply" and result.draft_reply:
            sfx.emit(
                kind="email_sent",
                summary=f"auto_reply draft saved (not sent): {t.title}",
                payload={"task_id": t.id, "draft": result.draft_reply},
                task_id=t.id,
                reversible=False,
            )


# ─── task advancement ───────────────────────────────────────────────────
async def _advance_tasks(batch: int = 5) -> int:
    """Walk each state once per tick, bounded by batch size."""
    processed = 0

    for state, handler in (
        ("PENDING", _handle_pending),
        ("SCHEDULED", _handle_scheduled),
        ("READY", _handle_ready),
        ("BLOCKED", _handle_blocked),
        ("MONITORING", _handle_monitoring),
        ("DONE", _handle_done),
    ):
        with session_scope() as db:
            stmt = select(Task).where(Task.state == state).order_by(Task.updated_at.asc()).limit(batch)
            rows = db.execute(stmt).scalars().all()
            task_ids = [r.id for r in rows]
        for tid in task_ids:
            try:
                did = await handler(tid)
                if did:
                    processed += 1
            except RateLimitError:
                # Don't fail the task; let the next tick retry once the cooldown clears.
                log.warning("advance %s %s rate-limited; pausing", state, tid)
                _trigger_rate_limit_cooldown()
                return processed
            except Exception as e:  # pragma: no cover
                log.exception("advance %s %s failed: %s", state, tid, e)
                with session_scope() as db:
                    t = db.get(Task, tid)
                    if t:
                        t.error = f"{e}\n{traceback.format_exc()[:2000]}"
                        t.state = "FAILED"
                        t.updated_at = now_utc()
                events.publish("task.updated", {"task_id": tid, "state": "FAILED"})
    return processed


async def _handle_pending(task_id: str) -> bool:
    task = _task_dict(task_id)
    if task is None:
        return False
    message = _message_for(task)
    plan = await run_planner(task, message)
    with session_scope() as db:
        t = db.get(Task, task_id)
        if not t:
            return False
        t.plan_json = plan.model_dump()
        t.skill_name = plan.skill or t.skill_name
        if plan.needs_context or any(s.context_needs_human for s in plan.steps):
            t.state = "HUMAN_INPUT_REQUIRED"
            if plan.needs_context:
                t.needs_context_json = list(plan.needs_context)
        else:
            t.state = "READY"
        if plan.auto_execute:
            t.auto_execute = True
        t.updated_at = now_utc()
        new_state = t.state
    events.publish("task.updated", {"task_id": task_id, "state": new_state})
    return True


async def _handle_scheduled(task_id: str) -> bool:
    now = now_utc()
    with session_scope() as db:
        t = db.get(Task, task_id)
        if not t:
            return False
        if t.next_run_at is None or t.next_run_at <= now:
            t.state = "READY"
            t.updated_at = now
    events.publish("task.updated", {"task_id": task_id, "state": "READY"})
    return True


async def _handle_ready(task_id: str) -> bool:
    if _running_task_lock.locked():
        return False
    async with _running_task_lock:
        task = _task_dict(task_id)
        if task is None or task.get("state") != "READY":
            return False
        with session_scope() as db:
            t = db.get(Task, task_id)
            if t:
                t.state = "RUNNING"
                t.updated_at = now_utc()
        events.publish("task.updated", {"task_id": task_id, "state": "RUNNING"})
        result = await run_executor(task, message=_message_for(task))
        await _post_execute(task_id, result)
    return True


async def _handle_blocked(task_id: str) -> bool:
    """If any pending_action for this task is `approved`, resume the executor."""
    with session_scope() as db:
        pending = (
            db.execute(
                select(PendingAction)
                .where(PendingAction.task_id == task_id, PendingAction.state == "approved")
            )
            .scalars()
            .first()
        )
    if not pending:
        return False
    if _running_task_lock.locked():
        return False
    async with _running_task_lock:
        task = _task_dict(task_id)
        if task is None:
            return False
        with session_scope() as db:
            t = db.get(Task, task_id)
            if t:
                t.state = "RUNNING"
                t.updated_at = now_utc()
        events.publish("task.updated", {"task_id": task_id, "state": "RUNNING"})
        reason = f"Approval received for {pending.tool_name}. Retry the step with the payload."
        result = await resume_executor(task, resume_reason=reason)
        with session_scope() as db:
            pa = db.get(PendingAction, pending.id)
            if pa:
                pa.state = "executed"
                pa.resolved_at = now_utc()
        await _post_execute(task_id, result)
    return True


async def _handle_monitoring(task_id: str) -> bool:
    """For MVP: re-enter RUNNING every N ticks so the executor can check on follow-ups. Real
    monitor predicates (e.g., 'wait until reply from X') would plug in here."""
    with session_scope() as db:
        t = db.get(Task, task_id)
        if not t:
            return False
        monitor = t.monitor_json or {}
        next_check = monitor.get("next_check_at")
    if next_check:
        from ..utils.timeparse import parse as _p

        dt = _p(next_check)
        if dt and dt > now_utc():
            return False
    # bring it back into the loop
    async with _running_task_lock:
        task = _task_dict(task_id)
        if not task:
            return False
        with session_scope() as db:
            tt = db.get(Task, task_id)
            if tt:
                tt.state = "RUNNING"
                tt.updated_at = now_utc()
        result = await resume_executor(task, resume_reason="monitoring follow-up")
        await _post_execute(task_id, result)
    return True


async def _handle_done(task_id: str) -> bool:
    """Run memory extractor once, compute recurrence, then leave the row alone."""
    with session_scope() as db:
        t = db.get(Task, task_id)
        if not t:
            return False
        if (t.input_json or {}).get("_reflected"):
            return False
    task = _task_dict(task_id)
    try:
        await run_memory_extractor(task, side_effects=sfx.list_effects(task_id=task_id, limit=20))
    except Exception as e:  # pragma: no cover
        log.warning("memory extract failed for %s: %s", task_id, e)

    with session_scope() as db:
        t = db.get(Task, task_id)
        if not t:
            return False
        payload = dict(t.input_json or {})
        payload["_reflected"] = True
        t.input_json = payload
        t.updated_at = now_utc()
        # recurrence: schedule next run
        if t.recurrence_cron:
            nxt = compute_next_run(t.recurrence_cron, now_utc())
            if nxt:
                t.next_run_at = nxt
                t.scheduled_for = nxt
                t.state = "SCHEDULED"
                events.publish("task.updated", {"task_id": task_id, "state": "SCHEDULED"})
        if t.skill_name:
            try:
                mem_store.record_workflow_outcome(t.skill_name, success=True)
            except Exception:
                pass
    return True


# ─── helpers ─────────────────────────────────────────────────────────────
async def _post_execute(task_id: str, result: dict[str, Any]) -> None:
    with session_scope() as db:
        t = db.get(Task, task_id)
        if not t:
            return
        if result.get("is_error"):
            t.error = result.get("error")
            t.state = "FAILED"
            events.publish("task.updated", {"task_id": task_id, "state": "FAILED"})
            return
        # if any pending_action is awaiting, we stay BLOCKED (set by the canUseTool callback)
        awaiting = (
            db.execute(
                select(PendingAction).where(
                    PendingAction.task_id == task_id, PendingAction.state == "awaiting"
                )
            )
            .scalars()
            .first()
        )
        if awaiting:
            t.state = "BLOCKED"
            events.publish("task.updated", {"task_id": task_id, "state": "BLOCKED"})
            return
        # if we weren't forced DONE by a mark_done call, and we have a monitor, go to MONITORING
        if t.state == "RUNNING":
            if t.monitor_json:
                t.state = "MONITORING"
                mon = dict(t.monitor_json)
                mon.setdefault("next_check_at", (now_utc() + timedelta(minutes=15)).isoformat())
                t.monitor_json = mon
                events.publish("task.updated", {"task_id": task_id, "state": "MONITORING"})
            else:
                t.state = "DONE"
                events.publish("task.updated", {"task_id": task_id, "state": "DONE"})
        t.updated_at = now_utc()


def _task_dict(task_id: str) -> dict[str, Any] | None:
    with session_scope() as db:
        t = db.get(Task, task_id)
        if not t:
            return None
        return {
            "id": t.id,
            "title": t.title,
            "rationale": t.rationale,
            "state": t.state,
            "kind": t.kind,
            "skill_name": t.skill_name,
            "plan_json": dict(t.plan_json or {}),
            "input_json": dict(t.input_json or {}),
            "priority": t.priority,
            "auto_execute": bool(t.auto_execute),
            "source_message_id": t.source_message_id,
            "sdk_session_id": t.sdk_session_id,
            "context_answers_json": dict(t.context_answers_json or {}),
            "monitor_json": dict(t.monitor_json or {}),
            "recurrence_cron": t.recurrence_cron,
        }


def _message_for(task: dict[str, Any]) -> dict[str, Any] | None:
    mid = task.get("source_message_id")
    if not mid:
        return None
    with session_scope() as db:
        m = db.get(IngestedMessage, mid)
        return _msg_to_dict(m) if m else None


def _msg_to_dict(m) -> dict[str, Any]:
    if m is None:
        return {}
    return {
        "id": m.id,
        "source": m.source,
        "source_id": m.source_id,
        "thread_key": m.thread_key,
        "sender": m.sender,
        "sender_display": m.sender_display,
        "recipients": list(m.recipients_json or []),
        "subject": m.subject,
        "body_text": m.body_text,
        "received_at": m.received_at.isoformat() if m.received_at else None,
    }


def enqueue_scheduled(skill_slug: str, *, input_json: dict[str, Any] | None = None, auto_execute: bool | None = None) -> str:
    """Called by the APScheduler cron registered for skills with a `schedule` frontmatter."""
    from ..skills.loader import get as get_skill

    s = get_skill(skill_slug)
    if not s:
        log.warning("enqueue_scheduled: unknown skill %s", skill_slug)
        return ""
    with session_scope() as db:
        t = Task(
            title=f"scheduled: {s.name}",
            rationale=s.description,
            state="SCHEDULED",
            kind="scheduled",
            skill_name=skill_slug,
            plan_json={"skill": skill_slug},
            input_json=input_json or {},
            priority=2,
            next_run_at=now_utc(),
            auto_execute=bool(s.no_permission if auto_execute is None else auto_execute),
            origin="schedule",
        )
        db.add(t)
        db.flush()
        tid = t.id
    events.publish("task.updated", {"task_id": tid, "state": "SCHEDULED"})
    return tid
