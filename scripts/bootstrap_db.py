#!/usr/bin/env python3
"""Bootstrap the local database.

Run this once after checking out the repo:

    python scripts/bootstrap_db.py

It creates SQLite tables, seeds the singleton user row from `.env`, ensures
`data/ingested/institutional_docs/.gitkeep` exists so the watcher doesn't fail, and
syncs `skills/<slug>/SKILL.md` files into the registry — printing what was registered.
"""

from __future__ import annotations

import sys
from pathlib import Path

# allow running from any cwd
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import get_settings  # noqa: E402
from app.db.migrations import init_db  # noqa: E402
from app.db.seed import seed_all  # noqa: E402
from app.logging import get_logger, setup_logging  # noqa: E402
from app.skills import loader as skill_loader  # noqa: E402


def main() -> int:
    settings = get_settings()
    setup_logging(settings.app_log_level)
    log = get_logger("bootstrap")

    log.info("ensuring data dirs")
    settings.ensure_dirs()

    # touch a gitkeep so the institutional_docs watcher has a stable target
    inst = settings.institutional_docs_dir_path
    inst.mkdir(parents=True, exist_ok=True)
    (inst / ".gitkeep").touch()

    log.info("init_db")
    init_db()

    log.info("seed_all")
    seed_all()

    log.info("sync skills from disk")
    skills = skill_loader.sync_from_disk()
    for s in skills:
        marker = "[cron]" if s.schedule else "      "
        auto = " auto" if s.no_permission else ""
        uses = f" uses={','.join(s.uses_skills)}" if s.uses_skills else ""
        log.info("  %s %s — %s%s%s", marker, s.slug, s.description[:80], auto, uses)
    log.info("registered %d skills", len(skills))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
