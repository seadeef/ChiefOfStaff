"""Starter skeletons the skill-synthesizer agent can fill in.

When the user describes a new workflow in chat, the synthesizer composes a SKILL.md from one of
these templates — it picks based on the canonical shape (scheduled vs reactive, notify channel,
allowed tools). We don't use them verbatim; we use them as few-shot guidance.
"""

from __future__ import annotations

SCHEDULED_IMESSAGE = """\
---
name: {slug}
description: {description}
schedule: "{cron}"
no_permission: true
notify_channel: imessage
allowed_tools:
  - rag_query
  - memory_read
  - gmail.list_unread
  - gmail.get_thread
  - imessage.send_imessage
inputs_schema:
  type: object
  properties:
    time_window_hours: {{ type: integer, default: 24 }}
---
{body}
"""

REACTIVE_EMAIL_REPLY = """\
---
name: {slug}
description: {description}
no_permission: false
notify_channel: null
allowed_tools:
  - rag_query
  - memory_read
  - person_get
  - person_upsert
  - gmail.get_thread
  - gmail.create_draft
  - gmail.send_email
inputs_schema:
  type: object
  properties:
    thread_id: {{ type: string }}
---
{body}
"""

SCHEDULED_SLACK = """\
---
name: {slug}
description: {description}
schedule: "{cron}"
no_permission: true
notify_channel: slack
allowed_tools:
  - rag_query
  - memory_read
  - slack.post_message
  - slack.list_channels
inputs_schema:
  type: object
  properties:
    channel: {{ type: string }}
---
{body}
"""


TEMPLATES = {
    "scheduled_imessage": SCHEDULED_IMESSAGE,
    "reactive_email_reply": REACTIVE_EMAIL_REPLY,
    "scheduled_slack": SCHEDULED_SLACK,
}
