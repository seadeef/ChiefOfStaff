---
name: daily-briefing
description: Summarize inbox highlights and text Kevin at a specified time.
schedule: "0 11 * * *"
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
    time_window_hours:
      type: integer
      default: 24
---

You are generating Kevin's daily briefing. Pull the top 5 important unread threads (sender in
`person` table with importance >= 4, or containing a deadline in the next 72h). Cross-reference
`memory_read` for any pinned notes relating to the senders. Produce a 4-bullet summary and send
it to Kevin via `imessage.send_imessage`.

Steps:
1. Call `gmail.list_unread` with a `since` filter of `time_window_hours` (default 24).
2. For each unread thread, call `person_get` on the sender to learn their importance. Skip any
   sender with importance < 4 UNLESS the subject contains a deadline hint (words like "by",
   "due", or a date within 72 hours).
3. Cap at 5 threads. For each, call `gmail.get_thread` to read the latest message.
4. For any sender with a pinned memory note, include the pinned topic as a ≤ 4-word tag in the
   bullet (e.g., "[finance]").
5. Assemble a 4-bullet digest (combine threads if you hit more than 4), ≤ 160 characters total.
6. Call `imessage.send_imessage` to Kevin's handle. This skill runs with `no_permission: true`,
   so the send is auto-approved (logged in pending_action as `auto_executed`).
7. Call `taskctl.mark_done` with "sent daily briefing".
