"""Slack MCP server.

Tools:
- list_channels, list_users (read-only)
- post_message, post_dm (approval-gated)
"""

from __future__ import annotations

from typing import Any

from app.logging import get_logger
from app.side_effects import recorder as sfx
from mcp_servers._runtime import slack_client, stubbed

log = get_logger("mcp.slack")


def main() -> None:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore
    except ImportError as e:  # pragma: no cover
        raise RuntimeError("mcp package not installed") from e

    mcp = FastMCP("slack")

    @mcp.tool()
    def list_channels(limit: int = 100) -> Any:
        """List public and private channels the token has access to."""
        c = slack_client()
        if c is None:
            return stubbed("no slack token")
        resp = c.conversations_list(types="public_channel,private_channel", limit=limit)
        return {"channels": resp.get("channels", [])}

    @mcp.tool()
    def list_users(limit: int = 100) -> Any:
        """List workspace members."""
        c = slack_client()
        if c is None:
            return stubbed("no slack token")
        resp = c.users_list(limit=limit)
        return {"members": resp.get("members", [])}

    @mcp.tool()
    def post_message(channel: str, text: str, thread_ts: str | None = None) -> Any:
        """Post to a channel (approval-gated)."""
        c = slack_client()
        if c is None:
            return stubbed("no slack token", channel=channel)
        resp = c.chat_postMessage(channel=channel, text=text, thread_ts=thread_ts)
        sfx.emit(
            kind="slack_posted",
            summary=f"channel {channel}: {text[:80]}",
            payload={"channel": channel, "ts": resp.get("ts"), "thread_ts": thread_ts, "text": text},
            external_id=resp.get("ts"),
            reversible=True,
            undo_payload={"channel": channel, "ts": resp.get("ts")},
        )
        return {"ok": bool(resp.get("ok")), "ts": resp.get("ts"), "channel": resp.get("channel")}

    @mcp.tool()
    def post_dm(user_id: str, text: str) -> Any:
        """Open a DM conversation with the user and post text (approval-gated)."""
        c = slack_client()
        if c is None:
            return stubbed("no slack token", user=user_id)
        open_resp = c.conversations_open(users=user_id)
        channel = (open_resp.get("channel") or {}).get("id")
        if not channel:
            return {"ok": False, "error": "dm open failed"}
        resp = c.chat_postMessage(channel=channel, text=text)
        sfx.emit(
            kind="slack_posted",
            summary=f"dm {user_id}: {text[:80]}",
            payload={"user": user_id, "channel": channel, "ts": resp.get("ts"), "text": text},
            external_id=resp.get("ts"),
            reversible=True,
            undo_payload={"channel": channel, "ts": resp.get("ts")},
        )
        return {"ok": bool(resp.get("ok")), "ts": resp.get("ts"), "channel": channel}

    mcp.run()


if __name__ == "__main__":  # pragma: no cover
    main()
