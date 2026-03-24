"""Planner role: produce a `TaskPlan` for one task.

Prefers an existing skill whenever one matches. If no skill matches, composes a minimal ordered list
of tool calls with `context_needs_human` flags on steps that require Kevin's input.
"""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from ..logging import get_logger
from ..skills import loader as skill_loader
from . import _runner, sdk
from .schemas import TaskPlan

log = get_logger(__name__)


async def run_planner(task: dict[str, Any], message: dict[str, Any] | None = None) -> TaskPlan:
    prompt = _format(task, message)
    opts = sdk.build_options("planner", task=task, message=message)
    res = await _runner.run_query(prompt=prompt, options=opts)
    return _parse(res.text, task)


def _format(task: dict[str, Any], message: dict[str, Any] | None) -> str:
    skills = skill_loader.get_registry()
    skill_lines = [f"- {s['slug']}: {s['frontmatter'].get('description','')}" for s in skills]
    skills_block = "\n".join(skill_lines) or "(none registered yet)"
    title = task.get("title", "")
    rationale = task.get("rationale", "")
    msg_block = ""
    if message:
        msg_block = (
            f"\nOriginal message:\nFrom: {message.get('sender_display') or message.get('sender','')}\n"
            f"Subject: {message.get('subject','')}\nBody:\n{(message.get('body_text') or '')[:2000]}\n"
        )
    return (
        f"Plan this task.\n\nTitle: {title}\nRationale: {rationale}\n{msg_block}\n"
        f"Registered skills:\n{skills_block}\n\n"
        "Respond with STRICT JSON matching the schema in the system prompt."
    )


def _parse(text: str, task: dict[str, Any]) -> TaskPlan:
    data = _runner.extract_json(text) or {}
    try:
        plan = TaskPlan.model_validate(data)
    except ValidationError as e:
        log.warning("planner JSON validation failed (%s); falling back to empty plan", e)
        plan = TaskPlan(steps=[], notes=f"planner parse error: {e}")
    # sanity: if plan references a skill that doesn't exist, drop it
    if plan.skill and not skill_loader.get(plan.skill):
        log.warning("planner picked unknown skill %r; treating as oneshot", plan.skill)
        plan.skill = None
    return plan
