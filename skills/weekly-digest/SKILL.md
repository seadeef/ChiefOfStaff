---
name: weekly-digest
description: Monday-morning iMessage summary of open tasks, upcoming items, and pinned notes.
schedule: "0 9 * * 1"
no_permission: true
notify_channel: imessage
allowed_tools:
  - rag_query
  - memory_read
  - imessage.send_imessage
inputs_schema:
  type: object
  properties: {}
---

It's Monday morning. Text Kevin a four-bullet digest, ≤ 160 characters total.

1. List any tasks currently in PENDING or HUMAN_INPUT_REQUIRED (via `memory_read` querying for
   "task queue open" — the memory extractor surfaces these as notes, or use available context
   already injected). Count them and pick the top 2 by priority for the digest.
2. List any SCHEDULED tasks or calendar items due in the next 7 days — shorten titles aggressively.
3. Query `memory_read` with tag `this-week` and include the single most important pinned note.
4. Compose 4 bullets, one per line, each ≤ 40 characters, prefixed with `• `. Example:
   • 3 tasks need review
   • Board mtg Wed 2pm
   • Finance close fri
   • Pinned: update 2026 bylaws
5. Call `imessage.send_imessage` with `to=Kevin's handle from the user singleton` and the 4-bullet
   body. This skill is `no_permission: true`, so the send proceeds without gating.
6. Call `taskctl.mark_done` with "sent Monday digest".
