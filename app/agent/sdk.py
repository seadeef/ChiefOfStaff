"""Claude Agent SDK wrapper.

Single entry point `build_options(role, task=None, **overrides) -> ClaudeAgentOptions`. Every role
(triage / planner / executor / chat / skill_synthesizer / memory_extractor) constructs its options
through here so model selection, system prompt assembly, MCP server wiring, allowed_tools, hooks,
and the `can_use_tool` gate are consistent.

We do not call `query()` here — each role module does that; this module just produces the options
object. That keeps the role modules short and testable (mock `build_options` in tests).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable, Optional

from ..config import get_settings
from ..logging import get_logger
from . import approvals, memory_injector, prompts

log = get_logger(__name__)


# ─── MCP server registration ────────────────────────────────────────────
def _mcp_servers_spec(roles_tools: Iterable[str]) -> dict[str, dict[str, Any]]:
    """Return an `mcp_servers` dict the SDK accepts.

    The SDK takes a mapping from server name → stdio config (command + args + env). We point every
    server at `python -m mcp_servers.<name>.server` — each module exposes a `main()`.
    """
    settings = get_settings()
    names = _server_names_for(roles_tools)
    servers: dict[str, dict[str, Any]] = {}
    for name in names:
        servers[name] = {
            "type": "stdio",
            "command": "python",
            "args": ["-m", f"mcp_servers.{name}.server"],
            "env": {
                "APP_ENV": settings.app_env,
                "APP_DB_URL": settings.app_db_url,
            },
        }
    return servers


def _server_names_for(tools: Iterable[str]) -> set[str]:
    out: set[str] = set()
    for t in tools:
        # supported forms: "rag_query", "gmail.send_email", "mcp__gcal__create_event"
        if "." in t:
            out.add(t.split(".", 1)[0])
        elif t.startswith("mcp__"):
            parts = t.split("__")
            if len(parts) >= 3:
                out.add(parts[1])
        else:
            # bare tool name: assume it belongs to rag or memory
            if t in {"rag_query", "rag_ingest_file", "rag_ingest_dir"}:
                out.add("rag")
            elif t in {"memory_read", "memory_write", "person_get", "person_upsert",
                       "workflow_get", "workflow_upsert"}:
                out.add("memory")
            elif t in {"queue_task", "schedule_task", "request_human_context",
                       "update_monitor_state", "mark_done"}:
                out.add("taskctl")
    # memory, rag, taskctl are ALWAYS available per plan
    out.update({"rag", "memory", "taskctl"})
    return out


def _normalize_allowed_tools(tools: Iterable[str]) -> list[str]:
    """Expand `gmail.send_email` → `mcp__gmail__send_email` so the SDK matches on the tool name."""
    out: list[str] = []
    for t in tools:
        if "." in t:
            server, name = t.split(".", 1)
            out.append(f"mcp__{server}__{name}")
        elif t.startswith("mcp__"):
            out.append(t)
        elif t in {"Read", "Grep", "Glob", "Agent", "Write", "Edit"}:
            out.append(t)  # SDK built-ins
        else:
            # bare → also try the mcp-prefixed version; the SDK will match whichever exists
            out.append(t)
            # try common routings
            for server in ("rag", "memory", "taskctl"):
                out.append(f"mcp__{server}__{t}")
    # dedupe, preserve order
    seen: set[str] = set()
    deduped = []
    for t in out:
        if t in seen:
            continue
        seen.add(t)
        deduped.append(t)
    return deduped


# ─── role → defaults ────────────────────────────────────────────────────
ROLE_DEFAULTS: dict[str, dict[str, Any]] = {
    "triage": {
        "system_prompt": prompts.TRIAGE,
        "tools": [
            "Read",
            "rag_query",
            "memory_read",
            "person_get",
            "workflow_get",
        ],
        "max_turns": 4,
    },
    "planner": {
        "system_prompt": prompts.PLANNER,
        "tools": [
            "Read",
            "rag_query",
            "memory_read",
            "person_get",
            "workflow_get",
            "gmail.get_thread",
            "gmail.search_threads",
            "gdrive.read_file",
            "gdrive.list_files",
            "slack.list_channels",
            "slack.list_users",
            "gcal.list_events",
            "gcal.find_free_slots",
        ],
        "max_turns": 6,
    },
    "executor": {
        "system_prompt": prompts.EXECUTOR,
        "tools": [
            # all read/write tools; the approval gate controls the side-effectful ones
            "rag_query",
            "memory_read",
            "memory_write",
            "person_get",
            "person_upsert",
            "workflow_get",
            "workflow_upsert",
            "gmail.list_unread",
            "gmail.get_thread",
            "gmail.search_threads",
            "gmail.create_draft",
            "gmail.send_email",
            "gcal.list_events",
            "gcal.find_free_slots",
            "gcal.create_event",
            "gcal.update_event",
            "gcal.delete_event",
            "gdrive.list_files",
            "gdrive.read_file",
            "gdrive.create_doc",
            "gdrive.create_folder",
            "gdrive.upload_file",
            "gdrive.share_file",
            "gdrive.edit_doc",
            "slack.post_message",
            "slack.post_dm",
            "slack.list_channels",
            "slack.list_users",
            "imessage.send_imessage",
            "taskctl.queue_task",
            "taskctl.schedule_task",
            "taskctl.request_human_context",
            "taskctl.update_monitor_state",
            "taskctl.mark_done",
        ],
        "max_turns": 16,
    },
    "chat": {
        "system_prompt": prompts.CHAT,
        "tools": [
            "Read",
            "rag_query",
            "memory_read",
            "memory_write",
            "person_get",
            "person_upsert",
            "workflow_get",
            "workflow_upsert",
            "gmail.list_unread",
            "gmail.get_thread",
            "gmail.search_threads",
            "gdrive.list_files",
            "gdrive.read_file",
            "gcal.list_events",
            "gcal.find_free_slots",
            "slack.list_channels",
            "slack.list_users",
            "taskctl.queue_task",
            "taskctl.schedule_task",
            "taskctl.mark_done",
        ],
        "max_turns": 8,
    },
    "skill_synthesizer": {
        "system_prompt": prompts.SKILL_SYNTHESIZER,
        "tools": ["Read", "rag_query", "memory_read"],
        "max_turns": 3,
    },
    "memory_extractor": {
        "system_prompt": prompts.MEMORY_EXTRACTOR,
        "tools": ["Read", "rag_query", "memory_read", "person_get", "workflow_get"],
        "max_turns": 3,
    },
}


def _model_for(role: str, task: dict[str, Any] | None) -> str:
    settings = get_settings()
    if role == "skill_synthesizer":
        return settings.model_synth
    if role == "planner":
        if task and int(task.get("priority", 3)) >= 4:
            return settings.model_planner_hi
        return settings.model_planner
    if role == "chat":
        return settings.model_chat
    return settings.model_default


def _make_stderr_logger(role: str):
    """Return a callback the SDK invokes for each line of subprocess stderr. We log at WARNING so
    the line is visible without DEBUG mode — subprocess crashes are exactly the kind of thing you
    want to see by default."""
    stderr_log = get_logger("app.agent.sdk.stderr")

    def _cb(line: str) -> None:
        line = line.rstrip("\n")
        if not line:
            return
        stderr_log.warning("[%s/cli] %s", role, line)

    return _cb


def _persona() -> str:
    """Load the agent-side persona file. Intentionally NOT `.claude/CLAUDE.md` — that path would
    also be read by the Claude Code harness if someone opens this repo, which would hijack the
    editor's own system prompt. We keep the persona scoped to the app package."""
    path = Path(get_settings().root_dir) / "app" / "agent" / "persona.md"
    if not path.exists():
        return ""
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def build_options(
    role: str,
    *,
    task: dict[str, Any] | None = None,
    message: dict[str, Any] | None = None,
    extra_text: str | None = None,
    extra_tools: Iterable[str] | None = None,
    resume: Optional[str] = None,
    max_turns: int | None = None,
):
    """Return a `ClaudeAgentOptions` instance. Import lazily so `app.*` imports cost nothing when
    the SDK is not installed (e.g., during tests that don't exercise the agent loop)."""
    try:
        from claude_agent_sdk import ClaudeAgentOptions
    except ImportError as e:  # pragma: no cover
        raise RuntimeError("claude-agent-sdk not installed; pip install -r requirements.txt") from e

    if role not in ROLE_DEFAULTS:
        raise ValueError(f"unknown role {role!r}")

    defaults = ROLE_DEFAULTS[role]
    tools = list(defaults["tools"]) + list(extra_tools or [])
    system_prompt = defaults["system_prompt"]

    context_block = memory_injector.for_role(
        role, task=task, message=message, extra_text=extra_text
    )
    persona = _persona()
    if persona:
        system_prompt = f"{persona}\n\n{system_prompt}"
    if context_block:
        system_prompt = f"{system_prompt}\n\n{context_block}"

    allowed_tools = _normalize_allowed_tools(tools)

    opts_kwargs: dict[str, Any] = {
        "model": _model_for(role, task),
        "system_prompt": system_prompt,
        "mcp_servers": _mcp_servers_spec(tools),
        "allowed_tools": allowed_tools,
        "permission_mode": "default",
        "max_turns": max_turns or defaults.get("max_turns", 8),
        # Capture stderr from the bundled `claude` subprocess. Without this, when the subprocess
        # exits non-zero the SDK only surfaces "Check stderr output for details" and the actual
        # error is lost. Route every line through our logger tagged with the role.
        "stderr": _make_stderr_logger(role),
    }
    if task and task.get("id"):
        opts_kwargs["can_use_tool"] = approvals.intercept(task["id"])
    if resume:
        opts_kwargs["resume"] = resume

    options = ClaudeAgentOptions(**opts_kwargs)

    # Stamp the role onto the options object so `_runner` can label log lines.
    try:
        object.__setattr__(options, "_app_role", role)
    except Exception:  # pragma: no cover  — frozen dataclass safety net
        pass

    log.info(
        "agent.options role=%s model=%s tools=%d mcp_servers=%d max_turns=%d gated=%s resume=%s",
        role,
        opts_kwargs["model"],
        len(allowed_tools),
        len(opts_kwargs["mcp_servers"]),
        opts_kwargs["max_turns"],
        bool(opts_kwargs.get("can_use_tool")),
        (resume or "")[:8] or "-",
    )
    if log.isEnabledFor(10):  # DEBUG
        log.debug("agent.options allowed_tools=%s", allowed_tools)
        log.debug("agent.options mcp_servers=%s", sorted(opts_kwargs["mcp_servers"].keys()))
        log.debug("agent.options system_prompt_chars=%d", len(opts_kwargs["system_prompt"] or ""))

    return options
