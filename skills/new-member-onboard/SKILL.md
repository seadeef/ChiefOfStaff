---
name: new-member-onboard
description: Welcome a new ACM member — upsert the person, draft a welcome email, optional Slack DM.
notify_channel: null
allowed_tools:
  - memory_read
  - person_get
  - person_upsert
  - gmail.create_draft
  - slack.post_dm
  - slack.list_users
uses_skills:
  - draft-email-reply
inputs_schema:
  type: object
  required: [name, email]
  properties:
    name:
      type: string
    email:
      type: string
    major:
      type: string
    role:
      type: string
      description: ACM role (e.g., "new general member", "board candidate").
---

You are onboarding a new ACM member.

1. Call `person_upsert` with `canonical_email=email`, `display_name=name`,
   `role=<role or "ACM member">`, `org="ACM at UCLA"`, `importance=2`, and include the `major`
   in the notes field if provided.
2. Query `memory_read` for "onboarding template" and any pinned notes about ACM welcome tone.
3. Draft a welcome email (approval-gated via `gmail.create_draft`). You may delegate to the child
   skill `draft-email-reply` if a matching thread exists (e.g., the member's introduction email);
   otherwise generate a fresh draft directly with `gmail.create_draft` — no `thread_id`, `to=email`,
   `subject="Welcome to ACM at UCLA"`.
4. If Slack is configured, call `slack.list_users` to find a handle matching `email` or `name`.
   If found, call `slack.post_dm` with a one-liner pointing to the newcomer channel. If not found,
   skip silently — do not invent a handle.
5. Call `taskctl.mark_done` with "onboarded <name>".
