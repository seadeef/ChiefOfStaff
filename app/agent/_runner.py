"""Shared helpers for driving `claude_agent_sdk.query()`.

Every role wants the same basic machinery: start a session, collect streamed messages, pick out the
last assistant text (or a structured JSON block), and optionally capture the SDK session id so the
task can resume later. We centralize that here.
"""

from __future__ import annotations

import json
import re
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


async def run_query(prompt: str, options: Any) -> RunResult:
    """Drive `claude_agent_sdk.query()` to completion."""
    try:
        from claude_agent_sdk import query  # type: ignore
    except ImportError as e:  # pragma: no cover
        raise RuntimeError("claude-agent-sdk not installed") from e

    result = RunResult()
    parts: list[str] = []

    async for message in query(prompt=prompt, options=options):
        result.messages.append(message)
        _accumulate(message, result, parts)
    result.text = "\n".join(p for p in parts if p).strip()
    return result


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
            btype = _get(block, "type", None)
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
