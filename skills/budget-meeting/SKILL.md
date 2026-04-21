---
name: budget-meeting
description: Handle an ACM budget email — reply with finance chair CC or schedule per Kevin's workflow.
notify_channel: null
allowed_tools:
  - rag_query
  - memory_read
  - person_get
  - gmail.get_thread
  - gmail.create_draft
  - gcal.find_free_slots
  - gcal.create_event
uses_skills:
  - draft-email-reply
  - respond-and-schedule
inputs_schema:
  type: object
  required: [thread_id]
  properties:
    thread_id:
      type: string
---

This is the ACM-specific budget-routing workflow.

1. Call `gmail.get_thread` to load the conversation.
2. Query `rag_query` + `memory_read` for "ACM finance workflow", "budget routing", and the
   sender's name. Pull any pinned note tagged `acm-finance` to identify the current finance chair.
3. Decide: does this email REQUEST A MEETING about budget, or just ask a budget question?
   - If it requests a meeting → delegate to the child skill `respond-and-schedule` using a
     1-hour duration, a window of the next 10 business days, and the thread id. The reply should
     CC the finance chair.
   - Otherwise → delegate to the child skill `draft-email-reply`. Pass an `instruction` that
     says "CC the ACM finance chair (<chair_email from memory>) and reference the approval
     threshold from the finance workflow note". The reply should NOT invent dollar figures — if
     the question asks for a number, call `taskctl.request_human_context`.
4. Call `taskctl.mark_done` with a one-sentence summary.
