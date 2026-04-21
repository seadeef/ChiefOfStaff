#!/usr/bin/env python3
"""One-shot OAuth loopback flow to obtain Google tokens for Gmail / Calendar / Drive.

Requires `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` in the environment. On success writes
the token JSON to `settings.google_token_path` (default `data/cache/google_token.json`).

Not run during tests — this starts a local web server on port 8765 and opens a browser.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import get_settings  # noqa: E402
from app.logging import get_logger, setup_logging  # noqa: E402

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.compose",
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/drive",
]


def main() -> int:
    settings = get_settings()
    setup_logging(settings.app_log_level)
    log = get_logger("fetch_google_tokens")

    if not settings.google_client_id or not settings.google_client_secret:
        print(
            "ERROR: GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET must be set in .env.\n"
            "Create OAuth credentials in Google Cloud Console (Desktop app) and paste them into .env.",
            file=sys.stderr,
        )
        return 2

    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        print(
            "ERROR: google-auth-oauthlib not installed. Run `pip install -r requirements.txt`.",
            file=sys.stderr,
        )
        return 2

    client_config = {
        "installed": {
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost:8765/"],
        }
    }

    flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
    creds = flow.run_local_server(port=8765, open_browser=True, prompt="consent")

    token_path = Path(settings.absolute(settings.google_token_path))
    token_path.parent.mkdir(parents=True, exist_ok=True)
    token_path.write_text(creds.to_json(), encoding="utf-8")
    log.info("wrote %s", token_path)

    parsed = json.loads(creds.to_json())
    print("OK — scopes:", ", ".join(parsed.get("scopes", [])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
