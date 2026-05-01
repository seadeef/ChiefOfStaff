"""APScheduler setup. One-shot `start()` wires every periodic job the worker owns.

Jobs:
- ingest.gmail/slack (120s), imessage (180s), gdrive (600s), institutional_docs (60s)
- task_pump.tick (30s)
- monitor_loop.tick (60s)
- skill_loader.sync_from_disk (60s)
- per-skill cron registered dynamically via `skills.loader.on_schedule_change`
"""

from __future__ import annotations

import asyncio
import threading
from typing import Any

from ..config import get_settings
from ..logging import get_logger
from ..skills import loader as skill_loader
from . import ingest_loop, monitor_loop, task_pump

log = get_logger(__name__)


class _Scheduler:
    def __init__(self):
        self._scheduler = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._registered_skill_jobs: dict[str, str] = {}  # slug -> job_id

    def start(self) -> None:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler

        settings = get_settings()
        self._scheduler = AsyncIOScheduler(timezone=settings.user_tz)
        s = self._scheduler

        if not settings.auto_agent:
            log.warning(
                "auto_agent=false: task_pump self-skips and skill cron schedules will NOT register. "
                "Chat endpoint still works; user-initiated agent calls still fire."
            )

        s.add_job(_wrap_async(task_pump.tick), "interval", seconds=settings.task_pump_seconds, id="task_pump")
        s.add_job(_sync_call(monitor_loop.tick), "interval", seconds=settings.monitor_loop_seconds, id="monitor")
        s.add_job(_sync_call(skill_loader.sync_from_disk), "interval", seconds=settings.skill_reload_seconds, id="skill_reload")

        s.add_job(_sync_call(ingest_loop.run_ingest, "gmail_live"), "interval", seconds=settings.gmail_poll_seconds, id="ingest_gmail")
        s.add_job(_sync_call(ingest_loop.run_ingest, "slack"), "interval", seconds=settings.slack_poll_seconds, id="ingest_slack")
        s.add_job(_sync_call(ingest_loop.run_ingest, "imessage"), "interval", seconds=settings.imessage_poll_seconds, id="ingest_imessage")
        s.add_job(_sync_call(ingest_loop.run_ingest, "gdrive"), "interval", seconds=settings.gdrive_poll_seconds, id="ingest_gdrive")
        s.add_job(_sync_call(ingest_loop.run_ingest, "institutional_docs"), "interval", seconds=settings.institutional_docs_poll_seconds, id="ingest_docs")

        skill_loader.on_schedule_change(self._reregister_skill)
        skill_loader.on_delete(self._unregister_skill)

        s.start()
        log.info("scheduler started")
        # prime once
        _sync_call(skill_loader.sync_from_disk)()

    def _reregister_skill(self, skill_row: dict[str, Any]) -> None:
        if not self._scheduler:
            return
        slug = skill_row["slug"]
        cron = skill_row.get("schedule_cron")
        existing = self._registered_skill_jobs.pop(slug, None)
        if existing:
            try:
                self._scheduler.remove_job(existing)
            except Exception:
                pass
        if not cron:
            return
        if not get_settings().auto_agent:
            log.debug("auto_agent=false: not registering cron for skill %s (%s)", slug, cron)
            return
        try:
            from apscheduler.triggers.cron import CronTrigger

            trigger = CronTrigger.from_crontab(cron)
        except Exception as e:
            log.warning("bad cron %r for skill %s: %s", cron, slug, e)
            return
        job = self._scheduler.add_job(
            _sync_call(task_pump.enqueue_scheduled, slug),
            trigger=trigger,
            id=f"skill-cron-{slug}",
            replace_existing=True,
        )
        self._registered_skill_jobs[slug] = job.id
        log.info("skill %s scheduled: %s", slug, cron)

    def _unregister_skill(self, slug: str) -> None:
        jid = self._registered_skill_jobs.pop(slug, None)
        if jid and self._scheduler:
            try:
                self._scheduler.remove_job(jid)
                log.info("skill %s schedule removed", slug)
            except Exception:
                pass


_singleton = _Scheduler()


def start() -> None:
    _singleton.start()


def _wrap_async(fn):
    async def _run(*args, **kwargs):
        try:
            return await fn(*args, **kwargs)
        except Exception as e:  # pragma: no cover
            log.exception("job %s failed: %s", fn.__name__, e)

    return _run


def _sync_call(fn, *fixed_args, **fixed_kwargs):
    """APScheduler wants sync callables for non-coroutine jobs; spawn a thread to isolate slow IO."""
    def _run(*args, **kwargs):
        a = list(fixed_args) + list(args)
        k = {**fixed_kwargs, **kwargs}
        t = threading.Thread(target=lambda: _safely_call(fn, *a, **k), daemon=True)
        t.start()

    return _run


def _safely_call(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except Exception as e:  # pragma: no cover
        log.exception("scheduled job %s failed: %s", fn.__name__, e)
