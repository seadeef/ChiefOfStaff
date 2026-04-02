"""Gmail MCP server.

Tools:
- list_unread, get_thread, search_threads (read-only)
- create_draft, send_email (side-effectful; approval-gated by default)
"""

from __future__ import annotations

import base64
from email.mime.text import MIMEText
from typing import Any

from app.logging import get_logger
from app.side_effects import recorder as sfx
from mcp_servers._runtime import google_service, stubbed

log = get_logger("mcp.gmail")


def _mime(to: list[str], subject: str, body: str, cc: list[str] | None = None) -> str:
    msg = MIMEText(body)
    msg["to"] = ", ".join(to)
    if cc:
        msg["cc"] = ", ".join(cc)
    msg["subject"] = subject
    return base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")


def main() -> None:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore
    except ImportError as e:  # pragma: no cover
        raise RuntimeError("mcp package not installed") from e

    mcp = FastMCP("gmail")

    @mcp.tool()
    def list_unread(max_results: int = 20) -> Any:
        """List the user's unread threads."""
        svc = google_service("gmail", "v1")
        if svc is None:
            return stubbed("no gmail credentials")
        resp = svc.users().messages().list(userId="me", q="is:unread", maxResults=max_results).execute()
        return {"messages": resp.get("messages", []), "resultSizeEstimate": resp.get("resultSizeEstimate", 0)}

    @mcp.tool()
    def get_thread(thread_id: str) -> Any:
        """Fetch a full thread with all its messages."""
        svc = google_service("gmail", "v1")
        if svc is None:
            return stubbed("no gmail credentials", thread_id=thread_id)
        t = svc.users().threads().get(userId="me", id=thread_id, format="full").execute()
        return {"id": t.get("id"), "historyId": t.get("historyId"), "messages": t.get("messages", [])}

    @mcp.tool()
    def search_threads(query: str, max_results: int = 20) -> Any:
        """Gmail-search query (`from:`, `before:`, etc.)."""
        svc = google_service("gmail", "v1")
        if svc is None:
            return stubbed("no gmail credentials")
        resp = svc.users().threads().list(userId="me", q=query, maxResults=max_results).execute()
        return {"threads": resp.get("threads", [])}

    @mcp.tool()
    def create_draft(to: list[str], subject: str, body: str, cc: list[str] | None = None, thread_id: str | None = None) -> Any:
        """Create a Gmail draft (approval-gated)."""
        svc = google_service("gmail", "v1")
        if svc is None:
            return stubbed("no gmail credentials", to=to, subject=subject)
        raw = _mime(to, subject, body, cc)
        payload: dict[str, Any] = {"message": {"raw": raw}}
        if thread_id:
            payload["message"]["threadId"] = thread_id
        resp = svc.users().drafts().create(userId="me", body=payload).execute()
        sfx.emit(
            kind="email_sent",
            summary=f"draft to {', '.join(to)}: {subject}",
            payload={"draft_id": resp.get("id"), "to": to, "subject": subject, "is_draft": True},
            reversible=False,
        )
        return {"draft_id": resp.get("id"), "thread_id": (resp.get("message") or {}).get("threadId")}

    @mcp.tool()
    def send_email(to: list[str], subject: str, body: str, cc: list[str] | None = None, thread_id: str | None = None) -> Any:
        """Send an email (approval-gated)."""
        svc = google_service("gmail", "v1")
        if svc is None:
            return stubbed("no gmail credentials", to=to, subject=subject)
        raw = _mime(to, subject, body, cc)
        body_req: dict[str, Any] = {"raw": raw}
        if thread_id:
            body_req["threadId"] = thread_id
        resp = svc.users().messages().send(userId="me", body=body_req).execute()
        sfx.emit(
            kind="email_sent",
            summary=f"to {', '.join(to)}: {subject}",
            payload={"message_id": resp.get("id"), "to": to, "subject": subject, "cc": cc or []},
            external_id=resp.get("id"),
            reversible=False,
        )
        return {"message_id": resp.get("id"), "thread_id": resp.get("threadId")}

    mcp.run()


if __name__ == "__main__":  # pragma: no cover
    main()
