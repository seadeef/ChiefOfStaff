"""Shared pytest fixtures.

Two fixtures do the heavy lifting:

- `db_tempfile` — swap `APP_DB_URL` to a tempfile-backed SQLite, bust the lru_cache around
  `get_settings`, call `init_db()`, and yield. Also reseeds so routes that expect a user row work.
- `rag_tempdir` — swap `APP_RAG_DIR` to a tmp directory so Chroma doesn't pollute the repo.

Both are autouse=False so individual tests opt in. We also import `app.db.engine` and reset its
module-level engine cache when the tempfile fixture activates, so a fresh url takes effect.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterator

import pytest


def _reset_engine_cache() -> None:
    from app.db import engine as eng

    eng._engine = None  # type: ignore[attr-defined]
    eng._SessionLocal = None  # type: ignore[attr-defined]


def _reset_settings_cache() -> None:
    from app.config import get_settings

    get_settings.cache_clear()


@pytest.fixture
def db_tempfile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("APP_DB_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("APP_API_KEY", "test-key")
    _reset_settings_cache()
    _reset_engine_cache()

    from app.db.migrations import init_db
    from app.db.seed import ensure_user

    init_db()
    ensure_user()
    yield db_path
    _reset_engine_cache()
    _reset_settings_cache()


@pytest.fixture
def rag_tempdir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    rag_dir = tmp_path / "rag"
    rag_dir.mkdir()
    monkeypatch.setenv("APP_RAG_DIR", str(rag_dir))
    _reset_settings_cache()
    yield rag_dir
    _reset_settings_cache()


@pytest.fixture
def skills_tempdir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Point `skill_loader.skills_root()` at a tmp directory for the duration of the test."""
    root = tmp_path / "skills"
    root.mkdir()
    from app.skills import loader as sl

    monkeypatch.setattr(sl, "skills_root", lambda: root)
    yield root


def pytest_configure(config):  # pragma: no cover
    os.environ.setdefault("APP_ENV", "test")
    os.environ.setdefault("APP_API_KEY", "test-key")
