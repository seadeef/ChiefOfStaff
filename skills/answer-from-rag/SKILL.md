---
name: answer-from-rag
description: Answer a factual question from institutional docs, memory, and ingested history.
notify_channel: null
allowed_tools:
  - rag_query
  - memory_read
inputs_schema:
  type: object
  required: [question]
  properties:
    question:
      type: string
      description: Kevin's question in natural language.
---

You are answering one question for Kevin. Stay grounded — never fabricate.

1. Call `rag_query` with the question and a `k` of 6 across institutional docs, memory, gmail,
   gdrive, slack, and imessage sources.
2. Also call `memory_read` with the question; include any pinned notes that look relevant.
3. If the best hit has similarity < 0.5 OR nothing in memory is clearly on-topic, call
   `taskctl.request_human_context` with one targeted clarifying question — do not guess.
4. Otherwise compose a 1–2 sentence answer in Kevin's voice. Cite which source type you drew from
   in parentheses (e.g., "(institutional_docs)"), never a URL you weren't given.
5. Call `taskctl.mark_done` with the same 1–2 sentences.
