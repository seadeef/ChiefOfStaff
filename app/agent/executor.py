"""Executor role: drive a task plan to completion.

Two entry points:

- `run_executor(task)` — fresh executor run for a READY task (first turn).
- `resume_executor(task, reason)` — session-resume after an approval or a human-context answer.

The executor relies on the `canUseTool` gate (bound by `sdk.build_options`) to pause on
side-effectful tools unless `task.auto_execute=True`.
"""

from __future__ import annotations

from typing import Any

from ..db.engine import session_scope
from ..db.models import Task
from ..logging import get_logger
from ..skills import loader as skill_loader
from ..utils.timeparse import now_utc
from . import _runner, sdk

log = get_logger(__name__)


async def run_executor(task: dict[str, Any], message: dict[str, Any] | None = None) -> dict[str, Any]:
    prompt = _initial_prompt(task, message)
    opts = sdk.build_options("executor", task=task, message=message)
    result = await _runner.run_query(prompt=prompt, options=opts)
    _persist_session(task["id"], result.session_id)
    return {
        "text": result.text,
        "tool_calls": result.tool_calls,
        "is_error": result.is_error,
        "error": result.error,
        "session_id": result.session_id,
    }


async def resume_executor(
    task: dict[str, Any],
    *,
    resume_reason: str = "resuming after approval",
) -> dict[str, Any]:
    session_id = task.get("sdk_session_id")
    if not session_id:
        return await run_executor(task)
    prompt = (
        f"{resume_reason}. If the next step is clear, proceed; otherwise call "
        "`taskctl.request_human_context` to ask Kevin. When the task is complete, call "
        "`taskctl.mark_done` with a one-sentence summary."
    )
    opts = sdk.build_options("executor", task=task, resume=session_id)
    result = await _runner.run_query(prompt=prompt, options=opts)
    _persist_session(task["id"], result.session_id or session_id)
    return {
        "text": result.text,
        "tool_calls": result.tool_calls,
        "is_error": result.is_error,
        "error": result.error,
        "session_id": result.session_id or session_id,
    }


def _initial_prompt(task: dict[str, Any], message: dict[str, Any] | None) -> str:
    title = task.get("title", "")
    rationale = task.get("rationale", "")
    plan = task.get("plan_json") or {}
    skill_slug = plan.get("skill") or task.get("skill_name")
    msg_block = ""
    if message:
        msg_block = (
            f"\nOriginal message (verbatim, DO NOT mutate):\n"
            f"From: {message.get('sender_display') or message.get('sender','')}\n"
            f"Subject: {message.get('subject','')}\n"
            f"Body:\n{(message.get('body_text') or '')[:3000]}\n"
        )
    skill_body = ""
    if skill_slug:
        sk = skill_loader.get(skill_slug)
        if sk:
            skill_body = (
                f"\n\nSkill `{sk.slug}` instructions (authoritative for this run):\n"
                f"{sk.body.strip()}\n"
            )
    steps_block = ""
    if plan.get("steps"):
        steps_block = "\n\nProposed steps (rough plan; refine as you go):\n" + "\n".join(
            f"- {s.get('tool')}({s.get('input', {})}) — {s.get('rationale','')}"
            for s in plan["steps"]
        )
    context_answers = task.get("context_answers_json") or {}
    ctx_block = ""
    if context_answers:
        ctx_block = "\n\nKevin provided these answers earlier:\n" + "\n".join(
            f"- {k}: {v}" for k, v in context_answers.items()
        )
    return (
        f"Execute this task.\n\nTitle: {title}\nRationale: {rationale}"
        f"{msg_block}{skill_body}{steps_block}{ctx_block}\n\n"
        "Work step-by-step. Use the MCP tools. When done, call `taskctl.mark_done`."
    )


def _persist_session(task_id: str, session_id: str | None) -> None:
    if not session_id:
        return
    with session_scope() as db:
        t = db.get(Task, task_id)
        if t and t.sdk_session_id != session_id:
            t.sdk_session_id = session_id
            t.updated_at = now_utc()
