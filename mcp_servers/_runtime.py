"""Shared helpers for MCP stdio servers.

We don't require the MCP SDK to be present to import these modules — the `main()` entry points
lazy-import it. The helpers here are for credential lookup and stub detection, shared across servers.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from app.config import get_settings
from app.logging import get_logger

log = get_logger("mcp")


def google_creds():
    settings = get_settings()
    path = Path(settings.absolute(settings.google_token_path))
    if not path.exists():
        return None
    try:
        from google.oauth2.credentials import Credentials  # type: ignore

        return Credentials.from_authorized_user_file(str(path))
    except Exception as e:
        log.warning("google creds load failed: %s", e)
        return None


def google_service(name: str, version: str):
    creds = google_creds()
    if creds is None:
        return None
    try:
        from googleapiclient.discovery import build  # type: ignore

        return build(name, version, credentials=creds, cache_discovery=False)
    except Exception as e:
        log.warning("google %s %s build failed: %s", name, version, e)
        return None


def slack_client():
    """Build a WebClient from slackdump-style creds: xoxc token + xoxd cookie."""
    settings = get_settings()
    path = Path(settings.absolute(settings.slack_token_path))
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text("utf-8"))
    except Exception:
        return None
    token = data.get("access_token")
    cookie = data.get("cookie")
    if not token:
        return None
    try:
        from slack_sdk import WebClient  # type: ignore
    except ImportError:
        return None
    headers = {"Cookie": f"d={cookie}"} if cookie else None
    return WebClient(token=token, headers=headers)


def stubbed(reason: str, **extra: Any) -> dict[str, Any]:
    return {"stubbed": True, "reason": reason, **extra}


def env_flag(name: str, default: bool = False) -> bool:
    v = os.environ.get(name)
    if v is None:
        return default
    return v.lower() in ("1", "true", "yes", "on")
