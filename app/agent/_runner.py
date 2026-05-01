"""Shared helpers for driving `claude_agent_sdk.query()`.

Every role wants the same basic machinery: start a session, collect streamed messages, pick out the
last assistant text (or a structured JSON block), and optionally capture the SDK session id so the
task can resume later. We centralize that here.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from typing import Any

from ..logging import get_logger

log = get_logger(__name__)


@dataclass
class RunResult:
    text: str = ""
    session_id: str | None = None
    messages: list[Any] = field(default_factory=list)
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    is_error: bool = False
    error: str | None = None


class RateLimitError(Exception):
    """Raised when the bundled `claude` CLI surfaces an Anthropic 429 inside the assistant text.

    The SDK doesn't expose 429s as a typed error — it streams the rate-limit message back as if
    it were normal text content, then exits the subprocess non-zero. We sniff for it and re-raise
    so callers can back off instead of marking the work as failed."""


def _looks_like_rate_limit(text: str) -> bool:
    if not text:
        return False
    t = text.lower()
    return ("request rejected (429)" in t) or ("rate limit" in t and "input tokens" in t)


async def run_query(prompt: str, options: Any) -> RunResult:
    """Drive `claude_agent_sdk.query()` to completion.

    Logs one INFO line per call (role, model, duration, text/tool counts) plus a WARN if the
    run completed with no text — that's the silent-failure tell. DEBUG drops to per-message
    detail (block kinds, lengths, tool names). Raises `RateLimitError` on Anthropic 429s.
    """
    try:
        from claude_agent_sdk import query  # type: ignore
    except ImportError as e:  # pragma: no cover
        raise RuntimeError("claude-agent-sdk not installed") from e

    role = _role_of(options)
    model = _option_attr(options, "model")
    log.info("agent.query start role=%s model=%s prompt_chars=%d", role, model, len(prompt or ""))
    if log.isEnabledFor(10):  # DEBUG
        log.debug("agent.query prompt=%s", _truncate(prompt, 800))

    result = RunResult()
    parts: list[str] = []
    msg_count = 0
    started = time.monotonic()
    sdk_exc: Exception | None = None

    try:
        async for message in query(prompt=prompt, options=options):
            msg_count += 1
            result.messages.append(message)
            _accumulate(message, result, parts)
            _log_message(message, msg_count)
    except Exception as e:
        sdk_exc = e

    result.text = "\n".join(p for p in parts if p).strip()
    duration = time.monotonic() - started

    if sdk_exc is not None:
        if _looks_like_rate_limit(result.text):
            log.warning("agent.query role=%s rate-limited (429) after %d msgs in %.2fs", role, msg_count, duration)
            raise RateLimitError(result.text) from sdk_exc
        raise sdk_exc

    log.info(
        "agent.query done  role=%s msgs=%d text_chars=%d tool_calls=%d session=%s err=%s in %.2fs",
        role, msg_count, len(result.text), len(result.tool_calls),
        (result.session_id or "")[:8] or "-",
        result.error or "-",
        duration,
    )
    if not result.text and not result.tool_calls and not result.is_error:
        log.warning("agent.query returned no text and no tool calls (role=%s) — check block parsing", role)
    if log.isEnabledFor(10):  # DEBUG
        log.debug("agent.query final text=%s", _truncate(result.text, 800))
    return result


def _log_message(message: Any, idx: int) -> None:
    if not log.isEnabledFor(10):  # DEBUG
        return
    cls = message.__class__.__name__
    content = _get(message, "content", None)
    if isinstance(content, list):
        kinds: list[str] = []
        text_payloads: list[str] = []
        for b in content:
            k = _block_kind(b) or "?"
            if k == "text":
                text = _get(b, "text", "") or ""
                kinds.append(f"text({len(text)})")
                if text:
                    text_payloads.append(text)
            elif k == "tool_use":
                kinds.append(f"tool_use({_get(b, 'name', '')})")
            else:
                kinds.append(k)
        log.debug("agent.query msg[%d] %s blocks=[%s]", idx, cls, ", ".join(kinds))
        for t in text_payloads:
            log.debug("agent.query msg[%d] text=%s", idx, _truncate(t, 800))
    else:
        sub = _get(message, "subtype", None)
        err = _get(message, "is_error", None)
        # ResultMessage carries the assembled `result` text + a flag for tool-call errors. When the
        # subprocess reports `is_error=True` the actual error is often inside the `result` field —
        # surface it at WARNING so it shows up even without DEBUG.
        result_text = _get(message, "result", None)
        log.debug("agent.query msg[%d] %s subtype=%s is_error=%s", idx, cls, sub, err)
        if err and result_text:
            log.warning(
                "agent.query msg[%d] %s reports is_error=True; result=%s",
                idx, cls, _truncate(str(result_text), 800),
            )


def _option_attr(options: Any, key: str) -> Any:
    return getattr(options, key, None)


def _role_of(options: Any) -> str:
    """Read the role tag stamped onto options by `sdk.build_options`."""
    return getattr(options, "_app_role", "?") or "?"


def _truncate(s: str, n: int) -> str:
    if not s:
        return ""
    if len(s) <= n:
        return s
    return f"{s[:n]}…[+{len(s) - n} chars]"


def _accumulate(message: Any, result: RunResult, parts: list[str]) -> None:
    # The SDK yields different message types (AssistantMessage / ResultMessage / etc.). We look for
    # `content` with blocks that have `type=='text'` or `type=='tool_use'`. The SDK may surface
    # these as dataclasses or as dicts; we handle both.
    content = _get(message, "content", None)
    if content is None:
        # ResultMessage-like
        sid = _get(message, "session_id", None)
        if sid:
            result.session_id = sid
        err = _get(message, "is_error", None)
        if err:
            result.is_error = True
            result.error = _get(message, "error", None) or _get(message, "subtype", None)
        return

    if isinstance(content, list):
        for block in content:
            btype = _block_kind(block)
            if btype == "text":
                text = _get(block, "text", "") or ""
                if text:
                    parts.append(text)
            elif btype == "tool_use":
                result.tool_calls.append(
                    {
                        "name": _get(block, "name", ""),
                        "input": _get(block, "input", {}) or {},
                        "id": _get(block, "id", None),
                    }
                )


def _block_kind(block: Any) -> str | None:
    """Classify an SDK content block.

    The SDK yields dataclass instances (TextBlock, ToolUseBlock, ToolResultBlock, ThinkingBlock)
    that do NOT have a `.type` attribute — the kind is encoded in the class name. Some code paths
    surface plain dicts with `"type": ...`. Handle both.
    """
    if isinstance(block, dict):
        return block.get("type")
    cls_name = block.__class__.__name__
    return {
        "TextBlock": "text",
        "ToolUseBlock": "tool_use",
        "ToolResultBlock": "tool_result",
        "ThinkingBlock": "thinking",
    }.get(cls_name) or getattr(block, "type", None)


def _get(obj: Any, key: str, default: Any = None) -> Any:
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


# ─── structured output helpers ───────────────────────────────────────────
_JSON_FENCE = re.compile(r"```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```", re.DOTALL)
_TAG_BLOCK = re.compile(r"<(\w+)>\s*(.*?)\s*</\1>", re.DOTALL)


def extract_json(text: str) -> Any | None:
    """Pull a JSON object/array out of LLM output. Falls back to the whole payload if it looks like
    bare JSON. Returns None on failure."""
    if not text:
        return None
    text = text.strip()
    m = _JSON_FENCE.search(text)
    if m:
        candidate = m.group(1)
    else:
        candidate = text if text.startswith("{") or text.startswith("[") else None
        if candidate is None:
            # sniff first `{` and last `}`
            try:
                start = text.index("{")
                end = text.rindex("}")
                candidate = text[start : end + 1]
            except ValueError:
                return None
    try:
        return json.loads(candidate)
    except json.JSONDecodeError as e:
        log.debug("extract_json failed: %s", e)
        return None


def extract_tagged_block(text: str, tag: str) -> str | None:
    for m in _TAG_BLOCK.finditer(text or ""):
        if m.group(1) == tag:
            return m.group(2)
    return None
