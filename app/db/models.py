"""SQLAlchemy ORM models.

Schema follows the plan exactly — every table uses a ULID string primary key plus created_at /
updated_at. Enums are kept as plain strings so we can introduce new states without a migration.
JSON columns are plain TEXT wrapped by SQLAlchemy's `JSON` type (which routes through sqlite_json1).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from ..utils.ids import new_id
from ..utils.timeparse import now_utc


# ─── task states ─────────────────────────────────────────────────────────
TASK_STATES = (
    "PENDING",
    "SCHEDULED",
    "HUMAN_INPUT_REQUIRED",
    "READY",
    "RUNNING",
    "BLOCKED",
    "MONITORING",
    "DONE",
    "CANCELLED",
    "FAILED",
)
TASK_KINDS = ("oneshot", "skill", "scheduled")
TASK_ORIGINS = ("triage", "chat", "schedule", "manual")
TRIAGE_STATES = ("pending", "in_progress", "skipped", "replied", "task_created", "failed")
PENDING_ACTION_STATES = ("awaiting", "approved", "rejected", "executed", "auto_executed")
SIDE_EFFECT_KINDS = (
    "email_sent",
    "event_created",
    "event_updated",
    "event_deleted",
    "doc_created",
    "doc_edited",
    "folder_created",
    "file_shared",
    "file_uploaded",
    "slack_posted",
    "imessage_sent",
    "memory_written",
    "skill_created",
    "skill_updated",
    "skill_deleted",
    "task_scheduled",
)
INGEST_SOURCES = (
    "gmail_live",
    "gdrive",
    "slack",
    "imessage",
    "memory",
    "institutional_docs",
)
SKILL_SOURCES = ("builtin", "user_taught")


class Base(DeclarativeBase):
    pass


def _id(prefix: str | None = None):
    return mapped_column(String(40), primary_key=True, default=lambda: new_id(prefix))


def _now_col():
    return mapped_column(DateTime(timezone=True), default=now_utc, server_default=func.now())


def _updated_col():
    return mapped_column(
        DateTime(timezone=True),
        default=now_utc,
        onupdate=now_utc,
        server_default=func.now(),
    )


# ─── singleton user ───────────────────────────────────────────────────────
class User(Base):
    __tablename__ = "user"
    id: Mapped[str] = _id("usr")
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    title: Mapped[str] = mapped_column(String(255), default="")
    timezone: Mapped[str] = mapped_column(String(64), default="America/Los_Angeles")
    created_at: Mapped[datetime] = _now_col()
    updated_at: Mapped[datetime] = _updated_col()


# ─── ingestion ────────────────────────────────────────────────────────────
class IngestCursor(Base):
    __tablename__ = "ingest_cursor"
    __table_args__ = (UniqueConstraint("source", "key", name="uq_ingest_cursor_source_key"),)
    id: Mapped[str] = _id("cur")
    source: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    key: Mapped[str] = mapped_column(String(255), nullable=False)
    cursor_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = _now_col()
    updated_at: Mapped[datetime] = _updated_col()


class IngestedMessage(Base):
    __tablename__ = "ingested_message"
    __table_args__ = (
        UniqueConstraint("source", "source_id", name="uq_ingested_message_source_sourceid"),
        Index("ix_ingested_message_thread", "source", "thread_key"),
    )
    id: Mapped[str] = _id("msg")
    source: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    source_id: Mapped[str] = mapped_column(String(255), nullable=False)
    thread_key: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    sender: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    sender_display: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    recipients_json: Mapped[Any] = mapped_column(JSON, default=list)
    subject: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    body_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    body_html: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    received_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    raw_payload_json: Mapped[Any] = mapped_column(JSON, default=dict)
    markdown_path: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    rag_doc_id: Mapped[Optional[str]] = mapped_column(
        String(40), ForeignKey("rag_document.id", ondelete="SET NULL"), nullable=True
    )
    triage_state: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    triage_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = _now_col()
    updated_at: Mapped[datetime] = _updated_col()


class RagDocument(Base):
    __tablename__ = "rag_document"
    id: Mapped[str] = _id("rag")
    source: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    source_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    path: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    content_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    indexed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[Any] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = _now_col()
    updated_at: Mapped[datetime] = _updated_col()


# ─── tasks & execution ───────────────────────────────────────────────────
class Task(Base):
    __tablename__ = "task"
    id: Mapped[str] = _id("tsk")
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_message_id: Mapped[Optional[str]] = mapped_column(
        String(40), ForeignKey("ingested_message.id", ondelete="SET NULL"), nullable=True, index=True
    )
    state: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING", index=True)
    kind: Mapped[str] = mapped_column(String(16), nullable=False, default="oneshot")
    skill_name: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, index=True)
    plan_json: Mapped[Any] = mapped_column(JSON, default=dict)
    input_json: Mapped[Any] = mapped_column(JSON, default=dict)
    priority: Mapped[int] = mapped_column(Integer, default=3)
    order_index: Mapped[float] = mapped_column(Integer, default=0)  # float-like for midpoint reorder
    scheduled_for: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    recurrence_cron: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    next_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    deadline: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    needs_context_json: Mapped[Any] = mapped_column(JSON, default=list)
    context_answers_json: Mapped[Any] = mapped_column(JSON, default=dict)
    monitor_json: Mapped[Any] = mapped_column(JSON, default=dict)
    sdk_session_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    auto_execute: Mapped[bool] = mapped_column(Boolean, default=False)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    origin: Mapped[str] = mapped_column(String(16), default="triage")
    created_at: Mapped[datetime] = _now_col()
    updated_at: Mapped[datetime] = _updated_col()

    source_message = relationship("IngestedMessage", lazy="joined", foreign_keys=[source_message_id])
    steps: Mapped[list["ExecutionStep"]] = relationship(
        "ExecutionStep", back_populates="task", cascade="all, delete-orphan"
    )
    pending_actions: Mapped[list["PendingAction"]] = relationship(
        "PendingAction", back_populates="task", cascade="all, delete-orphan"
    )
    side_effects: Mapped[list["SideEffect"]] = relationship(
        "SideEffect", back_populates="task", cascade="all, delete-orphan"
    )


class ExecutionStep(Base):
    __tablename__ = "execution_step"
    id: Mapped[str] = _id("stp")
    task_id: Mapped[str] = mapped_column(String(40), ForeignKey("task.id", ondelete="CASCADE"), index=True)
    step_index: Mapped[int] = mapped_column(Integer, default=0)
    tool_name: Mapped[str] = mapped_column(String(255))
    input_json: Mapped[Any] = mapped_column(JSON, default=dict)
    output_json: Mapped[Any] = mapped_column(JSON, default=dict)
    state: Mapped[str] = mapped_column(String(16), default="pending")  # pending|running|done|failed
    approved_by_user_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = _now_col()
    updated_at: Mapped[datetime] = _updated_col()

    task = relationship("Task", back_populates="steps")


class PendingAction(Base):
    __tablename__ = "pending_action"
    id: Mapped[str] = _id("act")
    task_id: Mapped[str] = mapped_column(String(40), ForeignKey("task.id", ondelete="CASCADE"), index=True)
    step_id: Mapped[Optional[str]] = mapped_column(
        String(40), ForeignKey("execution_step.id", ondelete="SET NULL"), nullable=True
    )
    tool_name: Mapped[str] = mapped_column(String(255))
    payload_json: Mapped[Any] = mapped_column(JSON, default=dict)
    preview_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    state: Mapped[str] = mapped_column(String(16), default="awaiting", index=True)
    auto_executed: Mapped[bool] = mapped_column(Boolean, default=False)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = _now_col()
    updated_at: Mapped[datetime] = _updated_col()

    task = relationship("Task", back_populates="pending_actions")


class SideEffect(Base):
    __tablename__ = "side_effect"
    id: Mapped[str] = _id("sfx")
    task_id: Mapped[Optional[str]] = mapped_column(
        String(40), ForeignKey("task.id", ondelete="SET NULL"), nullable=True, index=True
    )
    step_id: Mapped[Optional[str]] = mapped_column(
        String(40), ForeignKey("execution_step.id", ondelete="SET NULL"), nullable=True
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    external_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    payload_json: Mapped[Any] = mapped_column(JSON, default=dict)
    occurred_at: Mapped[datetime] = _now_col()
    reversible: Mapped[bool] = mapped_column(Boolean, default=False)
    undo_payload_json: Mapped[Any] = mapped_column(JSON, default=dict)
    undone_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = _now_col()
    updated_at: Mapped[datetime] = _updated_col()

    task = relationship("Task", back_populates="side_effects")


# ─── memory ──────────────────────────────────────────────────────────────
class Person(Base):
    __tablename__ = "person"
    id: Mapped[str] = _id("psn")
    canonical_email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    aliases_json: Mapped[Any] = mapped_column(JSON, default=list)
    display_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    role: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    org: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    importance: Mapped[int] = mapped_column(Integer, default=2)
    created_at: Mapped[datetime] = _now_col()
    updated_at: Mapped[datetime] = _updated_col()


class Workflow(Base):
    __tablename__ = "workflow"
    id: Mapped[str] = _id("wfl")
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    trigger_hints_json: Mapped[Any] = mapped_column(JSON, default=list)
    steps_json: Mapped[Any] = mapped_column(JSON, default=list)
    success_count: Mapped[int] = mapped_column(Integer, default=0)
    failure_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = _now_col()
    updated_at: Mapped[datetime] = _updated_col()


class MemoryNote(Base):
    __tablename__ = "memory_note"
    __table_args__ = (
        Index("ix_memory_note_topic", "topic"),
        Index("ix_memory_note_pinned", "pinned"),
    )
    id: Mapped[str] = _id("mem")
    topic: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    tags_json: Mapped[Any] = mapped_column(JSON, default=list)
    related_person_ids_json: Mapped[Any] = mapped_column(JSON, default=list)
    source_task_id: Mapped[Optional[str]] = mapped_column(
        String(40), ForeignKey("task.id", ondelete="SET NULL"), nullable=True
    )
    source_message_id: Mapped[Optional[str]] = mapped_column(
        String(40), ForeignKey("ingested_message.id", ondelete="SET NULL"), nullable=True
    )
    pinned: Mapped[bool] = mapped_column(Boolean, default=False)
    importance: Mapped[int] = mapped_column(Integer, default=2)
    created_at: Mapped[datetime] = _now_col()
    updated_at: Mapped[datetime] = _updated_col()


# ─── drafts / skills / logs ──────────────────────────────────────────────
class DraftArtifact(Base):
    __tablename__ = "draft_artifact"
    id: Mapped[str] = _id("drf")
    task_id: Mapped[Optional[str]] = mapped_column(
        String(40), ForeignKey("task.id", ondelete="CASCADE"), nullable=True, index=True
    )
    action_id: Mapped[Optional[str]] = mapped_column(
        String(40), ForeignKey("pending_action.id", ondelete="SET NULL"), nullable=True
    )
    kind: Mapped[str] = mapped_column(String(32))  # email_draft|event_draft|doc_draft|slack_draft|imessage_draft
    content_json: Mapped[Any] = mapped_column(JSON, default=dict)
    edited_by_user: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = _now_col()
    updated_at: Mapped[datetime] = _updated_col()


class SkillRegistry(Base):
    __tablename__ = "skill_registry"
    slug: Mapped[str] = mapped_column(String(128), primary_key=True)
    path: Mapped[str] = mapped_column(String(1024))
    frontmatter_json: Mapped[Any] = mapped_column(JSON, default=dict)
    body_hash: Mapped[str] = mapped_column(String(64))
    registered_at: Mapped[datetime] = _now_col()
    source: Mapped[str] = mapped_column(String(16), default="builtin")
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    schedule_cron: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    auto_execute_default: Mapped[bool] = mapped_column(Boolean, default=False)
    uses_skills_json: Mapped[Any] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = _now_col()
    updated_at: Mapped[datetime] = _updated_col()


class EventLog(Base):
    __tablename__ = "event_log"
    id: Mapped[str] = _id("evt")
    ts: Mapped[datetime] = _now_col()
    kind: Mapped[str] = mapped_column(String(64), index=True)
    task_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True, index=True)
    payload_json: Mapped[Any] = mapped_column(JSON, default=dict)


class SchemaVersion(Base):
    __tablename__ = "schema_version"
    version: Mapped[int] = mapped_column(Integer, primary_key=True)
    applied_at: Mapped[datetime] = _now_col()


ALL_MODELS = (
    User,
    IngestCursor,
    IngestedMessage,
    RagDocument,
    Task,
    ExecutionStep,
    PendingAction,
    SideEffect,
    Person,
    Workflow,
    MemoryNote,
    DraftArtifact,
    SkillRegistry,
    EventLog,
    SchemaVersion,
)
