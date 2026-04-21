---
name: doc-summary
description: Read a Google Drive document and store a ≤200-word summary as a memory note.
notify_channel: null
allowed_tools:
  - gdrive.read_file
  - rag_query
  - memory_write
inputs_schema:
  type: object
  required: [drive_file_id]
  properties:
    drive_file_id:
      type: string
    topic:
      type: string
      description: Optional focus for the summary (e.g., "action items only").
---

You are summarizing a single Google Drive doc into a reusable memory note.

1. Call `gdrive.read_file` with the `drive_file_id` input. Accept text, markdown, or extracted
   PDF content.
2. Optionally call `rag_query` with the document title + `topic` (if provided) to pull in
   institutional context that should frame the summary.
3. Produce a summary ≤ 200 words:
   - Lead with a one-sentence tl;dr.
   - Follow with 3–6 bullets of key decisions, action items, or facts.
   - Do NOT invent numbers or dates not in the source.
4. Call `memory_write` with `topic=<doc title>`, `content=<the summary>`,
   `tags=["doc-summary", drive_file_id, topic or "general"]`, `importance=2`, `pinned=false`.
5. Call `taskctl.mark_done` with "summarized <doc title>".
