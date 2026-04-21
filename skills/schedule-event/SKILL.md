---
name: schedule-event
description: Find a free slot and create a calendar event with the requested attendees.
notify_channel: null
allowed_tools:
  - memory_read
  - person_get
  - gcal.list_events
  - gcal.find_free_slots
  - gcal.create_event
inputs_schema:
  type: object
  required: [attendees, duration_minutes, window_start, window_end, summary]
  properties:
    attendees:
      type: array
      items: { type: string }
    duration_minutes:
      type: integer
    window_start:
      type: string
      description: ISO-8601 start of the window to search.
    window_end:
      type: string
      description: ISO-8601 end of the window to search.
    summary:
      type: string
    description:
      type: string
---

You are scheduling a calendar event for Kevin.

1. For each attendee email, call `person_get` to confirm the contact is known. Unknown attendees
   are not a blocker — just note them in the description.
2. Call `gcal.find_free_slots` with Kevin's calendar + every attendee calendar, inside the
   `window_start`/`window_end` window, with `duration_minutes`. Ask for at least 3 candidate slots.
3. If fewer than 2 slots exist, call `taskctl.request_human_context` asking whether to widen the
   window or drop an attendee.
4. Otherwise call `taskctl.request_human_context` with a numbered list of the top 3 slots and ask
   Kevin to pick one. Wait for the answer via the task's `context_answers_json`.
5. Once a slot is chosen, call `gcal.create_event` with `summary`, `description`, `start`, `end`,
   and the full attendee list. This call is approval-gated.
6. Call `taskctl.mark_done` with "scheduled <summary> on <date>".
