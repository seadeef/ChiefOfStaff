"""SSE `/events` endpoint backed by the in-process event bus."""

from __future__ import annotations

import json

from fastapi import APIRouter
from sse_starlette.sse import EventSourceResponse

from ..agent import events as bus
from .deps import AuthDep

router = APIRouter()


@router.get("/events")
async def stream_events(_auth: str = AuthDep):
    q = bus.subscribe()

    async def gen():
        # initial ping so clients know they're connected
        yield {"event": "ready", "data": json.dumps({"ok": True})}
        async for kind, payload in bus.async_iter(q):
            yield {"event": kind, "data": json.dumps(payload, default=str)}

    return EventSourceResponse(gen())
