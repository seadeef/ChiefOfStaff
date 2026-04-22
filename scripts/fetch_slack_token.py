#!/usr/bin/env python3
"""Capture a Slack user token + cookie pair using the slackdump auth flow.

We no longer use the official Slack OAuth app. Instead we reuse the browser session
credentials that slackdump (https://github.com/rusq/slackdump) captures via EZ-Login 3000:

  - ``xoxc-...`` user token (from the workspace web client)
  - ``xoxd-...`` ``d`` cookie (browser cookie that authorises the token)

Both are needed together — the WebClient sends the token as a Bearer and the cookie in
the ``Cookie`` header. They grant the same access the user's browser session has, so
DMs, mpims, private channels, and posting all work without installing a Slack app.

Usage:
    # 1. Install slackdump:  brew install slackdump  (or see upstream README)
    # 2. Authenticate once:  slackdump workspace new acm --auth-browser
    # 3. Print the captured creds so this script can save them:
    slackdump tools eztoken -w acm        # older builds
    slackdump auth info -w acm            # newer builds

    # Then run one of:
    SLACK_XOXC_TOKEN=xoxc-... SLACK_XOXD_COOKIE=xoxd-... \
        python scripts/fetch_slack_token.py

    # Or interactively — the script will prompt:
    python scripts/fetch_slack_token.py

Writes ``{"access_token": <xoxc>, "cookie": <xoxd>}`` to ``settings.slack_token_path``.
"""

from __future__ import annotations

import getpass
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import get_settings  # noqa: E402
from app.logging import get_logger, setup_logging  # noqa: E402


def _prompt(label: str, env_key: str, secret: bool) -> str:
    val = os.environ.get(env_key, "").strip()
    if val:
        return val
    reader = getpass.getpass if secret else input
    try:
        return reader(f"{label}: ").strip()
    except EOFError:
        return ""


def main() -> int:
    settings = get_settings()
    setup_logging(settings.app_log_level)
    log = get_logger("fetch_slack_token")

    token = _prompt("Slack xoxc token", "SLACK_XOXC_TOKEN", secret=True)
    cookie = _prompt("Slack xoxd cookie (value only, no 'd=' prefix)", "SLACK_XOXD_COOKIE", secret=True)

    if not token.startswith("xoxc-"):
        print("ERROR: token must start with 'xoxc-'", file=sys.stderr)
        return 2
    if not cookie.startswith("xoxd-"):
        print("ERROR: cookie must start with 'xoxd-'", file=sys.stderr)
        return 2

    token_path = Path(settings.absolute(settings.slack_token_path))
    token_path.parent.mkdir(parents=True, exist_ok=True)
    token_path.write_text(
        json.dumps({"access_token": token, "cookie": cookie}, indent=2),
        encoding="utf-8",
    )
    try:
        os.chmod(token_path, 0o600)
    except OSError:
        pass
    log.info("wrote %s", token_path)
    print(f"Saved Slack credentials to {token_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
