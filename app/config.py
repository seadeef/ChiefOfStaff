"""Runtime configuration loaded from environment + .env.

Every knob in the plan that might reasonably vary between dev machines lives here, so no other
module should read `os.environ` directly. `get_settings()` is memoized.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        env_prefix="",
        extra="ignore",
        case_sensitive=False,
    )

    # ─── app ────────────────────────────────────────────────────────────
    app_env: Literal["dev", "prod", "test"] = Field(default="dev", alias="APP_ENV")
    app_host: str = Field(default="127.0.0.1", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")
    app_api_key: str = Field(default="dev-local-key", alias="APP_API_KEY")
    app_db_url: str = Field(default="sqlite:///data/app.db", alias="APP_DB_URL")
    app_log_level: str = Field(default="INFO", alias="APP_LOG_LEVEL")
    app_cors_origins: str = Field(default="http://localhost:5173", alias="APP_CORS_ORIGINS")

    # user singleton
    user_email: str = Field(default="kevin@drymail.com", alias="APP_USER_EMAIL")
    user_name: str = Field(default="Kevin Toren", alias="APP_USER_NAME")
    user_title: str = Field(default="EVP, ACM at UCLA", alias="APP_USER_TITLE")
    user_tz: str = Field(default="America/Los_Angeles", alias="APP_USER_TZ")

    # ─── anthropic / models ────────────────────────────────────────────
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")
    model_default: str = Field(default="claude-sonnet-4-6", alias="APP_MODEL_DEFAULT")
    model_planner: str = Field(default="claude-sonnet-4-6", alias="APP_MODEL_PLANNER")
    model_planner_hi: str = Field(default="claude-opus-4-7", alias="APP_MODEL_PLANNER_HI")
    model_synth: str = Field(default="claude-opus-4-7", alias="APP_MODEL_SYNTH")
    model_chat: str = Field(default="claude-sonnet-4-6", alias="APP_MODEL_CHAT")

    # ─── rag ───────────────────────────────────────────────────────────
    rag_dir: str = Field(default="data/rag", alias="APP_RAG_DIR")
    rag_collection: str = Field(default="openclaw", alias="APP_RAG_COLLECTION")
    rag_embed_model: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2", alias="APP_RAG_EMBED_MODEL"
    )
    rag_chunk_size: int = Field(default=900, alias="APP_RAG_CHUNK_SIZE")
    rag_chunk_overlap: int = Field(default=120, alias="APP_RAG_CHUNK_OVERLAP")

    # ─── ingestion ─────────────────────────────────────────────────────
    ingest_dir: str = Field(default="data/ingested", alias="APP_INGEST_DIR")
    institutional_docs_dir: str = Field(
        default="data/ingested/institutional_docs", alias="APP_INSTITUTIONAL_DOCS_DIR"
    )
    gmail_poll_seconds: int = Field(default=120, alias="APP_GMAIL_POLL_SECONDS")
    slack_poll_seconds: int = Field(default=120, alias="APP_SLACK_POLL_SECONDS")
    imessage_poll_seconds: int = Field(default=180, alias="APP_IMESSAGE_POLL_SECONDS")
    gdrive_poll_seconds: int = Field(default=600, alias="APP_GDRIVE_POLL_SECONDS")
    institutional_docs_poll_seconds: int = Field(
        default=60, alias="APP_INSTITUTIONAL_DOCS_POLL_SECONDS"
    )
    task_pump_seconds: int = Field(default=30, alias="APP_TASK_PUMP_SECONDS")
    monitor_loop_seconds: int = Field(default=60, alias="APP_MONITOR_LOOP_SECONDS")
    skill_reload_seconds: int = Field(default=60, alias="APP_SKILL_RELOAD_SECONDS")

    # ─── google ────────────────────────────────────────────────────────
    google_client_id: str = Field(default="", alias="GOOGLE_CLIENT_ID")
    google_client_secret: str = Field(default="", alias="GOOGLE_CLIENT_SECRET")
    google_redirect_uri: str = Field(
        default="http://localhost:8765/oauth/google/callback", alias="GOOGLE_REDIRECT_URI"
    )
    google_token_path: str = Field(
        default="data/cache/google_token.json", alias="GOOGLE_TOKEN_PATH"
    )

    # ─── slack ─────────────────────────────────────────────────────────
    slack_client_id: str = Field(default="", alias="SLACK_CLIENT_ID")
    slack_client_secret: str = Field(default="", alias="SLACK_CLIENT_SECRET")
    slack_redirect_uri: str = Field(
        default="http://localhost:8766/oauth/slack/callback", alias="SLACK_REDIRECT_URI"
    )
    slack_token_path: str = Field(default="data/cache/slack_token.json", alias="SLACK_TOKEN_PATH")

    # ─── imessage ──────────────────────────────────────────────────────
    imessage_db_path: str = Field(
        default="~/Library/Messages/chat.db", alias="IMESSAGE_DB_PATH"
    )
    imessage_kevin_handle: str = Field(default="", alias="IMESSAGE_KEVIN_HANDLE")

    # ─── derived helpers ───────────────────────────────────────────────
    @field_validator("app_cors_origins")
    @classmethod
    def _strip_origins(cls, v: str) -> str:
        return v.strip()

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.app_cors_origins.split(",") if o.strip()]

    @property
    def root_dir(self) -> Path:
        return ROOT_DIR

    def absolute(self, rel: str) -> Path:
        """Resolve a path relative to the repo root."""
        p = Path(os.path.expanduser(rel))
        if p.is_absolute():
            return p
        return ROOT_DIR / p

    @property
    def db_path(self) -> Path:
        url = self.app_db_url
        if url.startswith("sqlite:///"):
            return self.absolute(url.removeprefix("sqlite:///"))
        raise RuntimeError(f"only sqlite is wired up right now, got {url!r}")

    @property
    def rag_dir_path(self) -> Path:
        return self.absolute(self.rag_dir)

    @property
    def ingest_dir_path(self) -> Path:
        return self.absolute(self.ingest_dir)

    @property
    def institutional_docs_dir_path(self) -> Path:
        return self.absolute(self.institutional_docs_dir)

    def ensure_dirs(self) -> None:
        for d in (
            self.db_path.parent,
            self.rag_dir_path,
            self.ingest_dir_path,
            self.institutional_docs_dir_path,
            self.absolute("data/cache"),
            self.absolute("logs"),
        ):
            d.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    s.ensure_dirs()
    return s
