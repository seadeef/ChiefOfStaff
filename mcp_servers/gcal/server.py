"""Google Calendar MCP server.

Tools:
- list_events, find_free_slots (read-only)
- create_event, update_event, delete_event (approval-gated)
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from app.logging import get_logger
from app.side_effects import recorder as sfx
from app.utils.timeparse import now_utc, parse
from mcp_servers._runtime import google_service, stubbed

log = get_logger("mcp.gcal")


def main() -> None:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore
    except ImportError as e:  # pragma: no cover
        raise RuntimeError("mcp package not installed") from e

    mcp = FastMCP("gcal")

    @mcp.tool()
    def list_events(calendar_id: str = "primary", time_min: str | None = None, time_max: str | None = None, max_results: int = 20) -> Any:
        """List events for a calendar between time_min and time_max (ISO 8601)."""
        svc = google_service("calendar", "v3")
        if svc is None:
            return stubbed("no gcal credentials")
        tmin = parse(time_min) or now_utc()
        tmax = parse(time_max) or (tmin + timedelta(days=7))
        resp = svc.events().list(
            calendarId=calendar_id,
            timeMin=tmin.isoformat(),
            timeMax=tmax.isoformat(),
            singleEvents=True,
            orderBy="startTime",
            maxResults=max_results,
        ).execute()
        return {"items": resp.get("items", [])}

    @mcp.tool()
    def find_free_slots(
        duration_minutes: int = 30,
        window_start: str | None = None,
        window_end: str | None = None,
        calendar_id: str = "primary",
    ) -> Any:
        """Compute free slots of the given duration within a time window using freebusy.query."""
        svc = google_service("calendar", "v3")
        if svc is None:
            return stubbed("no gcal credentials")
        start = parse(window_start) or now_utc()
        end = parse(window_end) or (start + timedelta(days=5))
        body = {
            "timeMin": start.isoformat(),
            "timeMax": end.isoformat(),
            "items": [{"id": calendar_id}],
        }
        resp = svc.freebusy().query(body=body).execute()
        busy = resp.get("calendars", {}).get(calendar_id, {}).get("busy", [])
        slots = _compute_free_slots(start, end, busy, duration_minutes)
        return {"slots": [{"start": s.isoformat(), "end": e.isoformat()} for s, e in slots]}

    @mcp.tool()
    def create_event(
        summary: str,
        start: str,
        end: str,
        calendar_id: str = "primary",
        description: str | None = None,
        attendees: list[str] | None = None,
        location: str | None = None,
    ) -> Any:
        """Create a calendar event (approval-gated)."""
        svc = google_service("calendar", "v3")
        if svc is None:
            return stubbed("no gcal credentials", summary=summary)
        body: dict[str, Any] = {
            "summary": summary,
            "start": {"dateTime": (parse(start) or now_utc()).isoformat()},
            "end": {"dateTime": (parse(end) or now_utc()).isoformat()},
        }
        if description:
            body["description"] = description
        if attendees:
            body["attendees"] = [{"email": a} for a in attendees]
        if location:
            body["location"] = location
        resp = svc.events().insert(calendarId=calendar_id, body=body).execute()
        sfx.emit(
            kind="event_created",
            summary=f"{summary} @ {start}",
            payload={"event_id": resp.get("id"), "summary": summary, "start": start, "end": end},
            external_id=resp.get("id"),
            reversible=True,
            undo_payload={"event_id": resp.get("id"), "calendar_id": calendar_id},
        )
        return {"event_id": resp.get("id"), "htmlLink": resp.get("htmlLink")}

    @mcp.tool()
    def update_event(event_id: str, fields: dict[str, Any], calendar_id: str = "primary") -> Any:
        """Patch an existing event (approval-gated)."""
        svc = google_service("calendar", "v3")
        if svc is None:
            return stubbed("no gcal credentials", event_id=event_id)
        before = svc.events().get(calendarId=calendar_id, eventId=event_id).execute()
        resp = svc.events().patch(calendarId=calendar_id, eventId=event_id, body=fields).execute()
        sfx.emit(
            kind="event_updated",
            summary=f"event {event_id} updated",
            payload={"event_id": event_id, "fields": fields},
            external_id=event_id,
            reversible=True,
            undo_payload={"event_id": event_id, "calendar_id": calendar_id, "before": before},
        )
        return {"event_id": resp.get("id")}

    @mcp.tool()
    def delete_event(event_id: str, calendar_id: str = "primary") -> Any:
        """Delete an event (approval-gated)."""
        svc = google_service("calendar", "v3")
        if svc is None:
            return stubbed("no gcal credentials", event_id=event_id)
        before = svc.events().get(calendarId=calendar_id, eventId=event_id).execute()
        svc.events().delete(calendarId=calendar_id, eventId=event_id).execute()
        sfx.emit(
            kind="event_deleted",
            summary=f"event {event_id} deleted",
            payload={"event_id": event_id, "before": before},
            external_id=event_id,
            reversible=False,  # delete is not reversible from our side
        )
        return {"ok": True, "event_id": event_id}

    mcp.run()


def _compute_free_slots(start, end, busy: list[dict], duration_minutes: int):
    dur = timedelta(minutes=duration_minutes)
    cursor = start
    slots: list[tuple] = []
    intervals = []
    for b in busy:
        bs = parse(b.get("start"))
        be = parse(b.get("end"))
        if bs and be:
            intervals.append((bs, be))
    intervals.sort()
    for bs, be in intervals:
        if bs - cursor >= dur:
            slots.append((cursor, bs))
        cursor = max(cursor, be)
    if end - cursor >= dur:
        slots.append((cursor, end))
    return slots


if __name__ == "__main__":  # pragma: no cover
    main()
