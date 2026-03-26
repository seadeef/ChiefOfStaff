"""Skill-synthesizer role: turn a natural-language description into a SKILL.md proposal.

We never write the file from the agent — the frontend shows a confirm modal and the actual write
happens via `POST /chat/confirm-skill` which calls `skills.loader.write_skill()`.
"""

from __future__ import annotations

import json
from typing import Any

from pydantic import ValidationError

from ..logging import get_logger
from . import _runner, sdk
from .schemas import SkillSpec

log = get_logger(__name__)


async def run_synthesizer(description: str, *, slug_hint: str | None = None) -> SkillSpec:
    prompt = _format(description, slug_hint)
    opts = sdk.build_options("skill_synthesizer", extra_text=description)
    res = await _runner.run_query(prompt=prompt, options=opts)
    return _parse(res.text, description, slug_hint)


def _format(description: str, slug_hint: str | None) -> str:
    extra = f"\nSuggested slug: {slug_hint}" if slug_hint else ""
    return (
        f"Kevin described a new skill:\n\n{description}\n{extra}\n\n"
        "Return ONE <skill>{...}</skill> block following the schema in the system prompt."
    )


def _parse(text: str, description: str, slug_hint: str | None) -> SkillSpec:
    tagged = _runner.extract_tagged_block(text, "skill")
    if tagged:
        try:
            data = json.loads(tagged)
        except json.JSONDecodeError:
            data = _runner.extract_json(tagged) or {}
    else:
        data = _runner.extract_json(text) or {}
    if not isinstance(data, dict):
        data = {}
    data.setdefault("slug", slug_hint or _slug_from(description))
    data.setdefault("name", data["slug"].replace("-", " ").title())
    data.setdefault("description", description.strip().splitlines()[0][:140])
    data.setdefault("body", description.strip())
    try:
        return SkillSpec.model_validate(data)
    except ValidationError as e:
        log.warning("skill synth parse failed (%s); wrapping minimally", e)
        return SkillSpec(
            slug=data.get("slug") or _slug_from(description),
            name=data.get("name") or "Untitled",
            description=data.get("description") or description[:140],
            body=data.get("body") or description,
        )


def _slug_from(description: str) -> str:
    import re

    base = re.sub(r"[^a-z0-9]+", "-", description.lower()).strip("-") or "skill"
    return base[:48]
