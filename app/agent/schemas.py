"""Pydantic schemas used across the agent layer.

These are the structured outputs we coerce from Claude responses (JSON parse + validation). Keeping
them in one module means both the agent that generates them and the worker that consumes them
share one contract.
"""

from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


# ─── triage ──────────────────────────────────────────────────────────────
TriageDecision = Literal["skip", "auto_reply", "create_task", "schedule", "escalate"]


class TriageResult(BaseModel):
    decision: TriageDecision = Field(..., description="What to do with this message.")
    reason: str = Field(..., description="One sentence why this decision.")
    priority: int = Field(default=3, ge=1, le=5)
    task_title: Optional[str] = Field(default=None, description="One-sentence AI 'what'.")
    task_rationale: Optional[str] = Field(default=None, description="One-sentence AI 'why'.")
    suggested_skill: Optional[str] = None
    draft_reply: Optional[str] = None
    auto_execute_suggestion: bool = Field(
        default=False,
        description="True only if an existing workflow / memory note explicitly authorizes autonomy.",
    )
    needs_context: list[str] = Field(
        default_factory=list,
        description="Missing info the user must provide before the task can run.",
    )


# ─── planner ─────────────────────────────────────────────────────────────
class PlanStep(BaseModel):
    tool: str = Field(..., description="MCP tool name like 'gmail.send_email' or 'rag_query'.")
    input: dict[str, Any] = Field(default_factory=dict)
    context_needs_human: bool = Field(default=False)
    rationale: Optional[str] = None


class TaskPlan(BaseModel):
    skill: Optional[str] = Field(
        default=None, description="Slug of the chosen skill, or None for a one-shot plan."
    )
    steps: list[PlanStep] = Field(default_factory=list)
    needs_context: list[str] = Field(default_factory=list)
    notes: Optional[str] = None
    auto_execute: bool = Field(default=False)


# ─── skill synthesis ─────────────────────────────────────────────────────
class SkillSpec(BaseModel):
    slug: str
    name: str
    description: str
    schedule_cron: Optional[str] = None
    no_permission: bool = False
    notify_channel: Optional[str] = None
    allowed_tools: list[str] = Field(default_factory=list)
    uses_skills: list[str] = Field(
        default_factory=list,
        description="Child skills this skill composes (slugs of existing skills).",
    )
    inputs_schema: dict[str, Any] = Field(default_factory=dict)
    body: str

    def to_frontmatter(self) -> dict[str, Any]:
        fm: dict[str, Any] = {
            "name": self.name,
            "description": self.description,
        }
        if self.schedule_cron:
            fm["schedule"] = self.schedule_cron
        if self.no_permission:
            fm["no_permission"] = True
        if self.notify_channel:
            fm["notify_channel"] = self.notify_channel
        if self.allowed_tools:
            fm["allowed_tools"] = list(self.allowed_tools)
        if self.uses_skills:
            fm["uses_skills"] = list(self.uses_skills)
        if self.inputs_schema:
            fm["inputs_schema"] = self.inputs_schema
        return fm


# ─── chat ────────────────────────────────────────────────────────────────
ChatActionKind = Literal["message", "queue_task", "schedule_task", "propose_skill"]


class ChatAction(BaseModel):
    kind: ChatActionKind
    payload: dict[str, Any] = Field(default_factory=dict)


class ChatResult(BaseModel):
    reply_text: str
    actions: list[ChatAction] = Field(default_factory=list)


# ─── memory extractor ────────────────────────────────────────────────────
class ExtractedMemory(BaseModel):
    notes: list[dict[str, Any]] = Field(default_factory=list)
    person_upserts: list[dict[str, Any]] = Field(default_factory=list)
    workflow_upserts: list[dict[str, Any]] = Field(default_factory=list)
