"""Parse `.claude/skills/<slug>/SKILL.md` files and keep `skill_registry` in sync.

Shape of a SKILL.md:

```
---
name: daily-briefing
description: Summarize inbox highlights and text Kevin at a specified time.
schedule: "0 11 * * *"
no_permission: true
notify_channel: imessage
allowed_tools: [rag_query, memory_read, ...]
inputs_schema: { ... }
---
<body — the system-prompt instructions the Planner/Executor will use>
```

On boot + every 60s + fs-watch, we re-read every SKILL.md under `.claude/skills/*/SKILL.md`,
upsert a `skill_registry` row, and emit callbacks so the worker can (re-)register APScheduler
cron jobs for anything with a `schedule`.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable, Optional

from sqlalchemy import select

from ..config import get_settings
from ..db.engine import session_scope
from ..db.models import SkillRegistry
from ..logging import get_logger
from ..utils.markdown import load as md_load

log = get_logger(__name__)

SKILLS_SUBDIR = Path(".claude") / "skills"

_schedule_callbacks: list[Callable[[dict[str, Any]], None]] = []
_delete_callbacks: list[Callable[[str], None]] = []


@dataclass
class Skill:
    slug: str
    path: Path
    frontmatter: dict[str, Any]
    body: str
    body_hash: str
    source: str  # builtin | user_taught

    @property
    def name(self) -> str:
        return str(self.frontmatter.get("name", self.slug))

    @property
    def description(self) -> str:
        return str(self.frontmatter.get("description", ""))

    @property
    def schedule(self) -> Optional[str]:
        v = self.frontmatter.get("schedule")
        return str(v) if v else None

    @property
    def no_permission(self) -> bool:
        return bool(self.frontmatter.get("no_permission", False))

    @property
    def notify_channel(self) -> Optional[str]:
        v = self.frontmatter.get("notify_channel")
        return str(v) if v else None

    @property
    def allowed_tools(self) -> list[str]:
        v = self.frontmatter.get("allowed_tools") or []
        return [str(x) for x in v]

    @property
    def inputs_schema(self) -> dict[str, Any]:
        v = self.frontmatter.get("inputs_schema") or {}
        return dict(v) if isinstance(v, dict) else {}


# ─── public API ──────────────────────────────────────────────────────────
def skills_root() -> Path:
    return get_settings().root_dir / SKILLS_SUBDIR


def iter_on_disk() -> Iterable[Path]:
    root = skills_root()
    if not root.exists():
        return []
    return sorted(root.glob("*/SKILL.md"))


def parse_file(path: Path) -> Optional[Skill]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as e:
        log.warning("skill read failed for %s: %s", path, e)
        return None
    fm, body = md_load(text)
    slug = path.parent.name
    h = hashlib.sha256(body.encode("utf-8")).hexdigest()
    source = "builtin"
    # heuristic: anything tagged in frontmatter wins
    if str(fm.get("source", "")).lower() == "user_taught":
        source = "user_taught"
    return Skill(slug=slug, path=path, frontmatter=fm, body=body, body_hash=h, source=source)


def sync_from_disk() -> list[Skill]:
    """Full reconciliation: upsert rows for every SKILL.md on disk, delete stale rows."""
    found: dict[str, Skill] = {}
    for p in iter_on_disk():
        s = parse_file(p)
        if s:
            found[s.slug] = s

    with session_scope() as db:
        existing = {row.slug: row for row in db.execute(select(SkillRegistry)).scalars().all()}
        # upsert
        for slug, s in found.items():
            row = existing.get(slug)
            if row is None:
                row = SkillRegistry(
                    slug=slug,
                    path=str(s.path),
                    frontmatter_json=s.frontmatter,
                    body_hash=s.body_hash,
                    source=s.source,
                    schedule_cron=s.schedule,
                    auto_execute_default=s.no_permission,
                    last_error=None,
                )
                db.add(row)
                log.info("skill registered: %s", slug)
                _fire_schedule(_row_to_dict(row))
            else:
                dirty = False
                if row.body_hash != s.body_hash:
                    row.body_hash = s.body_hash
                    dirty = True
                if row.frontmatter_json != s.frontmatter:
                    row.frontmatter_json = s.frontmatter
                    dirty = True
                if row.path != str(s.path):
                    row.path = str(s.path)
                    dirty = True
                if row.source != s.source:
                    row.source = s.source
                    dirty = True
                if row.schedule_cron != s.schedule:
                    row.schedule_cron = s.schedule
                    dirty = True
                if row.auto_execute_default != s.no_permission:
                    row.auto_execute_default = s.no_permission
                    dirty = True
                if dirty:
                    row.last_error = None
                    log.info("skill updated: %s", slug)
                    _fire_schedule(_row_to_dict(row))
        # delete
        for slug, row in existing.items():
            if slug not in found:
                log.info("skill removed: %s", slug)
                db.delete(row)
                _fire_delete(slug)

    return list(found.values())


def get(slug: str) -> Optional[Skill]:
    for p in iter_on_disk():
        if p.parent.name == slug:
            return parse_file(p)
    return None


def get_registry() -> list[dict[str, Any]]:
    with session_scope() as db:
        rows = db.execute(select(SkillRegistry).order_by(SkillRegistry.slug)).scalars().all()
        return [_row_to_dict(r) for r in rows]


def delete_on_disk(slug: str) -> bool:
    root = skills_root() / slug
    skill_file = root / "SKILL.md"
    if not skill_file.exists():
        return False
    skill_file.unlink()
    try:
        root.rmdir()
    except OSError:
        pass
    return True


def write_skill(slug: str, frontmatter: dict[str, Any], body: str, source: str = "user_taught") -> Path:
    """Used by the skill synthesizer and by `scripts/bootstrap_db.py`."""
    root = skills_root() / slug
    root.mkdir(parents=True, exist_ok=True)
    skill_file = root / "SKILL.md"
    # normalize frontmatter: ensure name + description + source
    fm = dict(frontmatter)
    fm.setdefault("name", slug)
    fm.setdefault("description", "")
    fm["source"] = source
    from ..utils.markdown import dump as md_dump

    skill_file.write_text(md_dump(fm, body), encoding="utf-8")
    log.info("skill written to %s", skill_file)
    return skill_file


# ─── callbacks for the worker/scheduler to subscribe to ────────────────
def on_schedule_change(cb: Callable[[dict[str, Any]], None]) -> None:
    _schedule_callbacks.append(cb)


def on_delete(cb: Callable[[str], None]) -> None:
    _delete_callbacks.append(cb)


def _fire_schedule(row: dict[str, Any]) -> None:
    for cb in list(_schedule_callbacks):
        try:
            cb(row)
        except Exception as e:  # pragma: no cover
            log.exception("schedule cb failed for %s: %s", row.get("slug"), e)


def _fire_delete(slug: str) -> None:
    for cb in list(_delete_callbacks):
        try:
            cb(slug)
        except Exception as e:  # pragma: no cover
            log.exception("delete cb failed for %s: %s", slug, e)


def _row_to_dict(row: SkillRegistry) -> dict[str, Any]:
    return {
        "slug": row.slug,
        "path": row.path,
        "frontmatter": dict(row.frontmatter_json or {}),
        "body_hash": row.body_hash,
        "source": row.source,
        "schedule_cron": row.schedule_cron,
        "auto_execute_default": bool(row.auto_execute_default),
        "last_error": row.last_error,
        "registered_at": row.registered_at.isoformat() if row.registered_at else None,
    }
