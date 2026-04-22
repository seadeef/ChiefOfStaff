import os

import requests
from dotenv import load_dotenv
from flask import Flask, redirect, request

load_dotenv()

app = Flask(__name__)

CLIENT_ID = os.environ["SLACK_CLIENT_ID"]
CLIENT_SECRET = os.environ["SLACK_CLIENT_SECRET"]
REDIRECT_URI = "https://localhost:3000/slack/oauth/callback"


@app.route("/")
def oauth_start():
    return redirect(
        f"https://slack.com/oauth/v2/authorize?client_id={CLIENT_ID}"
        f"&scope=channels:history,channels:join,channels:read"
        f"&user_scope=im:history,im:read,mpim:history,mpim:read"
        f"&redirect_uri={REDIRECT_URI}"
    )


@app.route("/slack/oauth/callback")
def oauth_callback():
    code = request.args.get("code")
    if not code:
        return "Error: no code parameter received from Slack", 400

    resp = requests.post(
        "https://slack.com/api/oauth.v2.access",
        data={
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "code": code,
            "redirect_uri": REDIRECT_URI,
        },
    )
    data = resp.json()

    if not data.get("ok"):
        return f"Slack error: {data.get('error', 'unknown')}", 400

    token = data.get("authed_user", {}).get("access_token", "No user token returned")
    return f"<h2>Slack User Token</h2><pre>{token}</pre>"


if __name__ == "__main__":
    app.run(port=3000, ssl_context="adhoc")
