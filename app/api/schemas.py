"""Request/response pydantic schemas for the HTTP API."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class TaskCreateIn(BaseModel):
    title: str
    rationale: Optional[str] = None
    skill_name: Optional[str] = None
    input_json: dict[str, Any] = Field(default_factory=dict)
    priority: int = 3
    scheduled_for: Optional[str] = None
    recurrence_cron: Optional[str] = None
    auto_execute: bool = False
    origin: str = "manual"
    source_message_id: Optional[str] = None


class TaskPatchIn(BaseModel):
    title: Optional[str] = None
    rationale: Optional[str] = None
    priority: Optional[int] = None
    order_index: Optional[float] = None
    scheduled_for: Optional[str] = None
    recurrence_cron: Optional[str] = None
    auto_execute: Optional[bool] = None
    context_answers_json: Optional[dict[str, Any]] = None
    state: Optional[str] = None


class ActionApproveIn(BaseModel):
    payload: Optional[dict[str, Any]] = None


class ChatIn(BaseModel):
    text: str
    history: list[dict[str, Any]] = Field(default_factory=list)
    session_id: Optional[str] = None


class ChatConfirmSkillIn(BaseModel):
    spec: dict[str, Any]


class MemoryNoteIn(BaseModel):
    topic: str
    content: str
    tags: list[str] = Field(default_factory=list)
    related_person_ids: list[str] = Field(default_factory=list)
    pinned: bool = False
    importance: int = 2


class PersonIn(BaseModel):
    canonical_email: str
    display_name: Optional[str] = None
    role: Optional[str] = None
    org: Optional[str] = None
    notes: Optional[str] = None
    aliases: list[str] = Field(default_factory=list)
    importance: int = 2


class WorkflowIn(BaseModel):
    name: str
    description: Optional[str] = None
    trigger_hints: list[str] = Field(default_factory=list)
    steps: list[dict[str, Any]] = Field(default_factory=list)


class SkillPatchIn(BaseModel):
    frontmatter: dict[str, Any]
    body: Optional[str] = None


class IngestRunIn(BaseModel):
    source: str
