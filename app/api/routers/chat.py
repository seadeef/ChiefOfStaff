"""Chat router with streaming + skill-confirmation.

- `POST /chat` — streams model output via SSE. Emits:
    event: token  { text }
    event: tool_use { name }
    event: action { action: {kind, payload} }    # includes propose_skill / queue_task / schedule_task
    event: session { id }
    event: done { text }
- `POST /chat/confirm-skill` — commits a previously-proposed skill spec to disk.
"""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, HTTPException
from sse_starlette.sse import EventSourceResponse

from ...agent import events
from ...agent.chat import stream_chat
from ...agent.schemas import SkillSpec
from ...side_effects import recorder as sfx
from ...skills import loader as skill_loader
from ..deps import AuthDep
from ..schemas import ChatConfirmSkillIn, ChatIn

router = APIRouter(tags=["chat"])


@router.post("/chat")
async def chat(body: ChatIn, _auth: str = AuthDep):
    async def gen():
        try:
            async for evt in stream_chat(body.text, history=body.history, session_id=body.session_id):
                kind = evt.get("event", "token")
                yield {"event": kind, "data": json.dumps(evt, default=str)}
        except Exception as e:  # pragma: no cover
            yield {"event": "error", "data": json.dumps({"error": str(e)})}

    return EventSourceResponse(gen())


@router.post("/chat/confirm-skill")
def confirm_skill(body: ChatConfirmSkillIn, _auth: str = AuthDep) -> dict[str, Any]:
    try:
        spec = SkillSpec.model_validate(body.spec)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"invalid skill spec: {e}")
    path = skill_loader.write_skill(spec.slug, spec.to_frontmatter(), spec.body, source="user_taught")
    skill_loader.sync_from_disk()
    sfx.emit(
        kind="skill_created",
        summary=f"skill {spec.slug} taught via chat",
        payload={"slug": spec.slug, "name": spec.name, "path": str(path)},
        external_id=spec.slug,
        reversible=True,
        undo_payload={"path": str(path)},
    )
    events.publish("skill.registered", {"slug": spec.slug, "path": str(path)})
    return {"ok": True, "slug": spec.slug, "path": str(path)}
