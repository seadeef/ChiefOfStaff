---
name: respond-and-schedule
description: Compose an email reply that proposes a meeting time, picking a free slot first.
notify_channel: null
allowed_tools:
  - rag_query
  - memory_read
  - person_get
  - gmail.get_thread
  - gmail.create_draft
  - gmail.send_email
  - gcal.list_events
  - gcal.find_free_slots
  - gcal.create_event
uses_skills:
  - schedule-event
  - draft-email-reply
inputs_schema:
  type: object
  required: [thread_id, meeting_duration_minutes, window_start, window_end]
  properties:
    thread_id:
      type: string
    meeting_duration_minutes:
      type: integer
    window_start:
      type: string
    window_end:
      type: string
---

You are composing a reply that both (a) offers a meeting time and (b) books the event once
agreed. This skill composes `schedule-event` and `draft-email-reply` — follow their instructions
for each phase, in order.

Phase 1 — `schedule-event`:
- Treat the thread's most recent sender as the second attendee (plus Kevin).
- Use `gcal.find_free_slots` to find 3 candidate slots; `duration_minutes` = `meeting_duration_minutes`.
- Pick the earliest slot that works for Kevin's calendar. Do NOT ask Kevin to choose — the reply
  below is what gets his review.

Phase 2 — `draft-email-reply`:
- Thread is the `thread_id` input; the `instruction` for the child is: "propose the chosen slot
  <start>–<end> and mention the event will be booked on confirmation".
- The draft must explicitly offer the chosen time and say "I've pencilled it in; let me know if
  that doesn't work".

Phase 3 — create the calendar event (gated):
- Once the draft is saved, call `gcal.create_event` with the chosen slot, both attendees, and the
  thread subject as the event summary. Include the thread link in the event description if
  available from `gmail.get_thread`.

Call `taskctl.mark_done` with "replied to <name> proposing <date> and booked tentative event".
