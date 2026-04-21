#!/usr/bin/env python3
"""Wrap the existing root-level `slack_oauth.py` and persist the returned user token.

The original `slack_oauth.py` renders the token in a browser page. This script invokes the same
Flask app but also writes the token to `settings.slack_token_path` when the callback fires, so the
MCP server can pick it up without copy-paste.

Run:
    python scripts/fetch_slack_token.py

This starts a local Flask app on port 3000 (HTTPS, adhoc cert) and prints the token on completion.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import get_settings  # noqa: E402
from app.logging import get_logger, setup_logging  # noqa: E402


def main() -> int:
    settings = get_settings()
    setup_logging(settings.app_log_level)
    log = get_logger("fetch_slack_token")

    if not settings.slack_client_id or not settings.slack_client_secret:
        print(
            "ERROR: SLACK_CLIENT_ID and SLACK_CLIENT_SECRET must be set in .env.",
            file=sys.stderr,
        )
        return 2

    try:
        from flask import Flask, redirect, request
    except ImportError:
        print("ERROR: flask not installed. Run `pip install -r requirements.txt`.", file=sys.stderr)
        return 2

    redirect_uri = "https://localhost:3000/slack/oauth/callback"
    app = Flask("slack_oauth_wrapper")

    client_id = settings.slack_client_id
    client_secret = settings.slack_client_secret
    token_path = Path(settings.absolute(settings.slack_token_path))
    token_path.parent.mkdir(parents=True, exist_ok=True)

    @app.route("/")
    def oauth_start():
        return redirect(
            f"https://slack.com/oauth/v2/authorize?client_id={client_id}"
            f"&scope=channels:history,channels:join,channels:read,chat:write,users:read"
            f"&user_scope=im:history,im:read,mpim:history,mpim:read,chat:write"
            f"&redirect_uri={redirect_uri}"
        )

    @app.route("/slack/oauth/callback")
    def oauth_callback():
        code = request.args.get("code")
        if not code:
            return "Error: no code", 400
        resp = requests.post(
            "https://slack.com/api/oauth.v2.access",
            data={
                "client_id": client_id,
                "client_secret": client_secret,
                "code": code,
                "redirect_uri": redirect_uri,
            },
            timeout=15,
        )
        data = resp.json()
        if not data.get("ok"):
            return f"Slack error: {data.get('error')}", 400
        token_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        log.info("wrote %s", token_path)
        user_token = data.get("authed_user", {}).get("access_token", "")
        bot_token = data.get("access_token", "")
        return (
            f"<h2>Slack tokens saved to {token_path}</h2>"
            f"<p>user={user_token[:12]}...</p><p>bot={bot_token[:12]}...</p>"
        )

    # os.environ flag for the dev-only adhoc cert warning
    os.environ.setdefault("WERKZEUG_RUN_MAIN", "true")
    app.run(port=3000, ssl_context="adhoc")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
