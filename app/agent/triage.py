"""Triage role: classify one ingested message into `TriageResult`.

Invoked by the task pump every tick for up to 10 pending `ingested_message` rows.
"""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from ..logging import get_logger
from . import _runner, sdk
from .schemas import TriageResult

log = get_logger(__name__)


async def run_triage(message: dict[str, Any]) -> TriageResult:
    prompt = _format_message(message)
    opts = sdk.build_options("triage", message=message)
    result = await _runner.run_query(prompt=prompt, options=opts)
    return _parse(result.text, message)


def _format_message(m: dict[str, Any]) -> str:
    subj = m.get("subject") or "(no subject)"
    sender = m.get("sender_display") or m.get("sender") or "(unknown)"
    body = (m.get("body_text") or "")[:4000]
    received = m.get("received_at") or ""
    source = m.get("source", "")
    return (
        f"Classify this message.\n\n"
        f"Source: {source}\nFrom: {sender}\nReceived: {received}\nSubject: {subj}\n\n"
        f"--- body ---\n{body}\n--- /body ---\n\n"
        "Respond with the JSON object described in the system prompt. No prose."
    )


def _parse(text: str, message: dict[str, Any]) -> TriageResult:
    data = _runner.extract_json(text) or {}
    try:
        return TriageResult.model_validate(data)
    except ValidationError as e:
        log.warning("triage JSON validation failed (%s); falling back to skip", e)
        return TriageResult(
            decision="skip",
            reason=f"triage parse error: {e}; message from {message.get('sender','?')}",
            priority=2,
        )
