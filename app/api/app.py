"""FastAPI app entry point.

Wires middleware + all routers + the SSE stream. Safe to run concurrently with the worker; they
share the SQLite db via WAL.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ..config import get_settings
from ..db.migrations import init_db
from ..db.seed import seed_all
from ..logging import get_logger, setup_logging
from . import sse
from .routers import (
    actions as actions_router,
    chat as chat_router,
    events as events_router,
    health as health_router,
    inbox as inbox_router,
    ingest as ingest_router,
    memory as memory_router,
    side_effects as side_effects_router,
    skills as skills_router,
    tasks as tasks_router,
)

log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(get_settings().app_log_level)
    init_db()
    try:
        seed_all()
    except Exception as e:  # pragma: no cover — don't let seed errors block the server
        log.warning("seed failed: %s", e)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Chief of Staff", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health_router.router)
    app.include_router(tasks_router.router)
    app.include_router(inbox_router.router)
    app.include_router(actions_router.router)
    app.include_router(skills_router.router)
    app.include_router(memory_router.router)
    app.include_router(chat_router.router)
    app.include_router(ingest_router.router)
    app.include_router(side_effects_router.router)
    app.include_router(events_router.router)
    app.include_router(sse.router)
    return app


app = create_app()
