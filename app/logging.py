"""Small logging helper so every module in `app.*` logs consistently.

We do not ship a full logging.config — this is a single-user dev tool. `get_logger(name)` returns
a stdlib logger pre-attached to a stderr handler.
"""

from __future__ import annotations

import logging
import os
import sys
from typing import Any

_DEFAULT_FORMAT = "%(asctime)s %(levelname)-7s %(name)s  %(message)s"
_DEFAULT_DATEFMT = "%H:%M:%S"
_configured = False


def _level_from_env() -> int:
    """Read APP_LOG_LEVEL directly from os.environ. We avoid `get_settings()` here to keep
    `app.logging` free of cross-module imports — every module imports this one at import time."""
    raw = (os.environ.get("APP_LOG_LEVEL") or "INFO").upper()
    return getattr(logging, raw, logging.INFO)


def setup_logging(level: str | int | None = None) -> None:
    """Configure the root logger. Idempotent for the handler, but the level is re-applied on every
    explicit call so that a later `setup_logging("DEBUG")` upgrades a previously default-configured
    logger.

    Without this re-apply: `get_logger()` is called at import time by many modules, each triggering
    `setup_logging()` with no args (→ INFO) before the entry point can pass the configured level.
    The first call would lock in INFO and DEBUG mode would silently do nothing.
    """
    global _configured
    if isinstance(level, str):
        resolved = getattr(logging, level.upper(), logging.INFO)
    elif level is None:
        resolved = None  # only set a level if the call is implicit-default and we haven't yet
    else:
        resolved = level

    root = logging.getLogger()
    if not _configured:
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(logging.Formatter(_DEFAULT_FORMAT, datefmt=_DEFAULT_DATEFMT))
        root.handlers.clear()
        root.addHandler(handler)
        # Implicit setup falls back to the env var so DEBUG mode works at import time too.
        root.setLevel(resolved if resolved is not None else _level_from_env())
        # silence noisy libs
        for noisy in ("httpx", "httpcore", "urllib3", "chromadb.telemetry", "sentence_transformers"):
            logging.getLogger(noisy).setLevel(logging.WARNING)
        _configured = True
        return

    # already configured: only update the level if the caller passed one explicitly.
    if resolved is not None and resolved != root.level:
        root.setLevel(resolved)


def get_logger(name: str, **kwargs: Any) -> logging.Logger:
    setup_logging()
    logger = logging.getLogger(name)
    for k, v in kwargs.items():
        setattr(logger, k, v)
    return logger
