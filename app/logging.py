"""Small logging helper so every module in `app.*` logs consistently.

We do not ship a full logging.config — this is a single-user dev tool. `get_logger(name)` returns
a stdlib logger pre-attached to a stderr handler.
"""

from __future__ import annotations

import logging
import sys
from typing import Any

_DEFAULT_FORMAT = "%(asctime)s %(levelname)-7s %(name)s  %(message)s"
_DEFAULT_DATEFMT = "%H:%M:%S"
_configured = False


def setup_logging(level: str | int = "INFO") -> None:
    global _configured
    if _configured:
        return
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter(_DEFAULT_FORMAT, datefmt=_DEFAULT_DATEFMT))
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    if isinstance(level, str):
        level = getattr(logging, level.upper(), logging.INFO)
    root.setLevel(level)
    # silence noisy libs
    for noisy in ("httpx", "httpcore", "urllib3", "chromadb.telemetry", "sentence_transformers"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    _configured = True


def get_logger(name: str, **kwargs: Any) -> logging.Logger:
    setup_logging()
    logger = logging.getLogger(name)
    for k, v in kwargs.items():
        setattr(logger, k, v)
    return logger
