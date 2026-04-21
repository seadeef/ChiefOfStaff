"""Executor role: drive a task plan to completion.

Two entry points:

- `run_executor(task)` — fresh executor run for a READY task (first turn).
- `resume_executor(task, reason)` — session-resume after an approval or a human-context answer.

The executor relies on the `canUseTool` gate (bound by `sdk.build_options`) to pause on
side-effectful tools unless `task.auto_execute=True`.

Composition: if the chosen skill declares `uses_skills`, we resolve those children and inline
their bodies into the parent's prompt under a "Child skills available" section. Their
`allowed_tools` are unioned into the options so the parent has permission to call any tool a
child depends on. Approvals remain scoped to the parent task id.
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
    plan = task.get("plan_json") or {}
    skill_slug = plan.get("skill") or task.get("skill_name")
    children = _resolve_children(skill_slug) if skill_slug else []
    prompt = _initial_prompt(task, message, children=children)
    extra_tools: list[str] = []
    for c in children:
        extra_tools.extend(c.allowed_tools)
    opts = sdk.build_options(
        "executor",
        task=task,
        message=message,
        extra_tools=extra_tools or None,
    )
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
    plan = task.get("plan_json") or {}
    skill_slug = plan.get("skill") or task.get("skill_name")
    children = _resolve_children(skill_slug) if skill_slug else []
    extra_tools: list[str] = []
    for c in children:
        extra_tools.extend(c.allowed_tools)
    opts = sdk.build_options(
        "executor",
        task=task,
        resume=session_id,
        extra_tools=extra_tools or None,
    )
    result = await _runner.run_query(prompt=prompt, options=opts)
    _persist_session(task["id"], result.session_id or session_id)
    return {
        "text": result.text,
        "tool_calls": result.tool_calls,
        "is_error": result.is_error,
        "error": result.error,
        "session_id": result.session_id or session_id,
    }


def _resolve_children(slug: str) -> list[Any]:
    """Walk `uses_skills` (deduplicated, BFS, depth-limited) and return the resolved Skill objects."""
    root = skill_loader.get(slug)
    if not root or not root.uses_skills:
        return []
    seen: set[str] = {slug}
    out: list[Any] = []
    frontier = list(root.uses_skills)
    # depth cap at 3 keeps composition cycles from blowing up the prompt
    for _depth in range(3):
        next_frontier: list[str] = []
        for child_slug in frontier:
            if child_slug in seen:
                continue
            seen.add(child_slug)
            child = skill_loader.get(child_slug)
            if child is None:
                log.warning("skill %s references missing child %s", slug, child_slug)
                continue
            out.append(child)
            for grandchild in child.uses_skills:
                if grandchild not in seen:
                    next_frontier.append(grandchild)
        if not next_frontier:
            break
        frontier = next_frontier
    return out


def _initial_prompt(
    task: dict[str, Any],
    message: dict[str, Any] | None,
    *,
    children: list[Any] | None = None,
) -> str:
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
    child_block = ""
    if children:
        parts = [
            "\n\nChild skills composed by this skill (follow their instructions when their phase runs):"
        ]
        for c in children:
            parts.append(f"\n--- child: {c.slug} — {c.description} ---\n{c.body.strip()}")
        parts.append(
            "\n---\nEach child phase is owned by this parent task; side-effectful calls are still"
            " gated through the same approval flow."
        )
        child_block = "".join(parts)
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
        f"{msg_block}{skill_body}{child_block}{steps_block}{ctx_block}\n\n"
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
