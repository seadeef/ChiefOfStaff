"""Chat role: streaming chat with tool access and skill-proposal detection.

Used by `POST /chat`. We call `sdk.build_options('chat')`, forward the user's message, and stream
partial tokens back to the caller. Along the way, if the assistant emits a `<skill_proposal>` JSON
block (see prompts.CHAT), we surface it as a `ChatAction(kind="propose_skill")`.
"""

from __future__ import annotations

import json
import time
from typing import Any, AsyncIterator

from ..logging import get_logger
from . import _runner, sdk
from .schemas import ChatAction, ChatResult

log = get_logger(__name__)


async def run_chat(
    user_text: str,
    *,
    history: list[dict[str, Any]] | None = None,
    session_id: str | None = None,
) -> ChatResult:
    opts = sdk.build_options("chat", resume=session_id, extra_text=user_text)
    prompt = _format_prompt(user_text, history or [])
    result = await _runner.run_query(prompt=prompt, options=opts)
    actions = _detect_actions(result.text)
    return ChatResult(reply_text=result.text, actions=actions)


async def stream_chat(
    user_text: str,
    *,
    history: list[dict[str, Any]] | None = None,
    session_id: str | None = None,
) -> AsyncIterator[dict[str, Any]]:
    """Async iterator yielding SSE-friendly event dicts as the chat progresses."""
    try:
        from claude_agent_sdk import query  # type: ignore
    except ImportError as e:  # pragma: no cover
        raise RuntimeError("claude-agent-sdk not installed") from e

    opts = sdk.build_options("chat", resume=session_id, extra_text=user_text)
    prompt = _format_prompt(user_text, history or [])
    log.info(
        "chat.stream start session=%s prompt_chars=%d history_turns=%d",
        (session_id or "")[:8] or "-",
        len(prompt),
        len(history or []),
    )
    if log.isEnabledFor(10):  # DEBUG
        log.debug("chat.stream prompt=%s", _runner._truncate(prompt, 800))

    accumulated: list[str] = []
    msg_count = 0
    tool_count = 0
    started = time.monotonic()

    async for message in query(prompt=prompt, options=opts):
        msg_count += 1
        _runner._log_message(message, msg_count)
        content = getattr(message, "content", None)
        if isinstance(content, list):
            for block in content:
                btype = _runner._block_kind(block)
                if btype == "text":
                    text = getattr(block, "text", None) or (block.get("text") if isinstance(block, dict) else "")
                    if text:
                        accumulated.append(text)
                        yield {"event": "token", "text": text}
                elif btype == "tool_use":
                    name = getattr(block, "name", None) or (block.get("name") if isinstance(block, dict) else "")
                    tool_count += 1
                    yield {"event": "tool_use", "name": name}
        sid = getattr(message, "session_id", None)
        if sid:
            yield {"event": "session", "id": sid}

    full = "\n".join(accumulated)
    actions = _detect_actions(full)
    duration = time.monotonic() - started
    log.info(
        "chat.stream done  msgs=%d text_chars=%d tool_calls=%d actions=%d in %.2fs",
        msg_count, len(full), tool_count, len(actions), duration,
    )
    if not full and not tool_count:
        log.warning("chat.stream returned no text and no tool calls — check block parsing")
    if log.isEnabledFor(10):  # DEBUG
        log.debug("chat.stream final text=%s", _runner._truncate(full, 800))

    for a in actions:
        yield {"event": "action", "action": a.model_dump()}
    yield {"event": "done", "text": full}


def _format_prompt(user_text: str, history: list[dict[str, Any]]) -> str:
    if not history:
        return user_text
    lines: list[str] = []
    for h in history[-10:]:
        role = h.get("role", "user")
        text = h.get("text") or h.get("content") or ""
        lines.append(f"[{role}] {text}")
    lines.append(f"[user] {user_text}")
    return "\n".join(lines)


def _detect_actions(text: str) -> list[ChatAction]:
    actions: list[ChatAction] = []
    data = _runner.extract_json(text)
    if isinstance(data, dict) and data.get("kind") == "propose_skill":
        try:
            actions.append(ChatAction(kind="propose_skill", payload=dict(data.get("payload") or {})))
        except Exception as e:  # pragma: no cover
            log.debug("skill proposal parse failed: %s", e)
    # multiple actions may appear as a top-level JSON array
    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict) and "kind" in item:
                try:
                    actions.append(ChatAction(kind=item["kind"], payload=dict(item.get("payload") or {})))
                except Exception:
                    continue
    return actions


def _as_json(obj: Any) -> str:
    try:
        return json.dumps(obj)
    except Exception:
        return str(obj)
