"""iMessage MCP server. Sends via AppleScript (osascript)."""

from __future__ import annotations

from typing import Any

from app.logging import get_logger
from app.side_effects import recorder as sfx
from app.utils import osascript

log = get_logger("mcp.imessage")


def _send(to: str, body: str) -> dict[str, Any]:
    to_esc = osascript.escape(to)
    body_esc = osascript.escape(body)
    script = (
        'tell application "Messages"\n'
        '  set targetService to 1st account whose service type = iMessage\n'
        f'  set targetBuddy to participant "{to_esc}" of targetService\n'
        f'  send "{body_esc}" to targetBuddy\n'
        "end tell"
    )
    return osascript.run_script(script, timeout=12)


def main() -> None:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore
    except ImportError as e:  # pragma: no cover
        raise RuntimeError("mcp package not installed") from e

    mcp = FastMCP("imessage")

    @mcp.tool()
    def send_imessage(to: str, body: str) -> Any:
        """Send an iMessage to `to` (email or phone). Approval-gated."""
        if not osascript.is_supported():
            return {"stubbed": True, "reason": "osascript unavailable (non-darwin)"}
        result = _send(to, body)
        if result.get("ok"):
            sfx.emit(
                kind="imessage_sent",
                summary=f"imessage to {to}: {body[:80]}",
                payload={"to": to, "body": body},
                reversible=False,
            )
        return result

    mcp.run()


if __name__ == "__main__":  # pragma: no cover
    main()
