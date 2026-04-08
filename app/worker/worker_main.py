"""Worker process entry point.

Run via `python -m app.worker.worker_main`. Sets up the db, starts the skill watcher, starts the
APScheduler, and runs forever on the asyncio event loop until SIGINT.
"""

from __future__ import annotations

import asyncio
import signal

from ..config import get_settings
from ..db.migrations import init_db
from ..db.seed import seed_all
from ..logging import get_logger, setup_logging
from ..skills import watcher as skill_watcher
from . import scheduler

log = get_logger(__name__)


async def _main():
    setup_logging(get_settings().app_log_level)
    init_db()
    seed_all()
    skill_watcher.start()
    scheduler.start()
    log.info("worker up")

    stop_event = asyncio.Event()

    def _stop(*_):
        log.info("stop signal received")
        stop_event.set()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _stop)
        except NotImplementedError:
            pass

    await stop_event.wait()
    skill_watcher.stop()
    log.info("worker shutting down")


def main():
    asyncio.run(_main())


if __name__ == "__main__":  # pragma: no cover
    main()
