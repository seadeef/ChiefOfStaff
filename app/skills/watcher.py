"""Filesystem watcher for `.claude/skills/*/SKILL.md`.

Uses `watchfiles` in a background thread (not asyncio) since the worker loop owns the main
event loop via APScheduler. On any change we call `loader.sync_from_disk()` which diffs and fires
the schedule/delete callbacks the scheduler subscribed to.
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Optional

from ..config import get_settings
from ..logging import get_logger
from . import loader

log = get_logger(__name__)

_thread: Optional[threading.Thread] = None
_stop = threading.Event()


def _run():
    try:
        from watchfiles import watch
    except ImportError:  # pragma: no cover
        log.warning("watchfiles unavailable; skill hot-reload disabled")
        return
    root = get_settings().root_dir / ".claude" / "skills"
    root.mkdir(parents=True, exist_ok=True)
    log.info("skill watcher up on %s", root)
    for changes in watch(str(root), stop_event=_stop, recursive=True):
        hot = [Path(p) for _, p in changes if p.endswith("SKILL.md")]
        if not hot:
            continue
        log.info("skill change detected: %s", hot)
        try:
            loader.sync_from_disk()
        except Exception as e:  # pragma: no cover
            log.exception("skill sync failed: %s", e)


def start() -> None:
    global _thread
    if _thread is not None and _thread.is_alive():
        return
    _stop.clear()
    _thread = threading.Thread(target=_run, name="skills-watcher", daemon=True)
    _thread.start()


def stop() -> None:
    _stop.set()
