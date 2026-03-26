"""Memory-extractor role: post-task reflection.

Runs on every `DONE` task via the Stop hook, produces an `ExtractedMemory`, and upserts the
notes/people/workflows with `pinned=False`. Kevin can later pin or edit them from the memory page.
"""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from ..logging import get_logger
from ..memory import store as mem_store
from . import _runner, sdk
from .schemas import ExtractedMemory

log = get_logger(__name__)


async def run_memory_extractor(task: dict[str, Any], *, side_effects: list[dict[str, Any]] | None = None) -> ExtractedMemory:
    prompt = _format(task, side_effects or [])
    opts = sdk.build_options("memory_extractor", task=task)
    res = await _runner.run_query(prompt=prompt, options=opts)
    data = _runner.extract_json(res.text) or {}
    try:
        parsed = ExtractedMemory.model_validate(data)
    except ValidationError as e:
        log.warning("memory extract parse failed (%s); returning empty", e)
        parsed = ExtractedMemory()
    _apply(parsed, task)
    return parsed


def _format(task: dict[str, Any], side_effects: list[dict[str, Any]]) -> str:
    sfx_block = "\n".join(f"- {s.get('kind')}: {s.get('summary','')}" for s in side_effects) or "(none)"
    steps = task.get("plan_json", {}).get("steps", [])
    steps_block = "\n".join(f"- {s.get('tool')}" for s in steps) or "(no plan)"
    return (
        f"Task completed.\n\nTitle: {task.get('title','')}\nRationale: {task.get('rationale','')}\n\n"
        f"Executed steps:\n{steps_block}\n\nSide effects recorded:\n{sfx_block}\n\n"
        "Extract durable memory as JSON per the system prompt."
    )


def _apply(extracted: ExtractedMemory, task: dict[str, Any]) -> None:
    src_task = task.get("id")
    src_msg = task.get("source_message_id")
    for note in extracted.notes:
        try:
            mem_store.write_note(
                topic=note.get("topic", "note"),
                content=note.get("content", ""),
                tags=note.get("tags") or [],
                related_person_ids=note.get("related_person_ids") or [],
                source_task_id=src_task,
                source_message_id=src_msg,
                pinned=bool(note.get("pinned", False)),
                importance=int(note.get("importance", 2)),
            )
        except Exception as e:  # pragma: no cover
            log.warning("memory note write failed: %s", e)
    for p in extracted.person_upserts:
        try:
            mem_store.upsert_person(
                canonical_email=str(p.get("canonical_email", "")).strip().lower(),
                display_name=p.get("display_name"),
                role=p.get("role"),
                org=p.get("org"),
                notes=p.get("notes"),
                importance=int(p.get("importance", 2)),
            )
        except Exception as e:  # pragma: no cover
            log.warning("person upsert failed: %s", e)
    for wf in extracted.workflow_upserts:
        try:
            mem_store.upsert_workflow(
                name=str(wf.get("name", "")).strip(),
                description=wf.get("description"),
                trigger_hints=wf.get("trigger_hints") or [],
                steps=wf.get("steps") or [],
            )
        except Exception as e:  # pragma: no cover
            log.warning("workflow upsert failed: %s", e)
