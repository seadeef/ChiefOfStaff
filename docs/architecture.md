# Architecture

## Data flow

Ingested messages become RAG documents, triage classifies them into tasks, the planner/executor
drives each task to DONE via the Claude Agent SDK, and every external mutation lands in the
`side_effect` log. The memory extractor runs after each DONE to upsert durable facts.

```
source (gmail/gdrive/slack/imessage/institutional_docs)
  → ingest poller  (markdown_writer + rag.store.add_file)
      → ingested_message row + rag_document row + chromadb vectors
  → task_pump._triage_pass
      → run_triage() — classifies into skip/auto_reply/create_task/schedule/escalate
      → Task(state=PENDING | SCHEDULED)
  → task_pump._advance_tasks
      → PENDING  → planner → READY (or HUMAN_INPUT_REQUIRED)
      → SCHEDULED (next_run_at ≤ now) → READY
      → READY    → executor (fresh query) → RUNNING
      → RUNNING  → [canUseTool gate] → BLOCKED or continue
      → BLOCKED  → approvals.resolve() → RUNNING again
      → RUNNING  → DONE or MONITORING
      → DONE     → memory_extractor + recurrence
```

## Task state machine

```mermaid
stateDiagram-v2
    [*] --> PENDING
    [*] --> SCHEDULED
    PENDING --> HUMAN_INPUT_REQUIRED : plan needs context
    PENDING --> READY               : plan ok
    HUMAN_INPUT_REQUIRED --> PENDING: /provide-context
    SCHEDULED --> READY             : next_run_at <= now
    READY --> RUNNING               : executor starts
    RUNNING --> BLOCKED             : canUseTool deny (manual)
    BLOCKED --> RUNNING             : action approved
    RUNNING --> MONITORING          : monitor_json set
    MONITORING --> RUNNING          : follow-up tick
    RUNNING --> DONE                : taskctl.mark_done
    RUNNING --> FAILED              : executor errors
    DONE --> SCHEDULED              : recurrence_cron set
    [*] --> CANCELLED               : POST /tasks/:id/cancel
```

## Approval gate

`app/agent/approvals.py::intercept(task_id)` returns a `can_use_tool` coroutine bound to a task.
The SDK invokes it before every tool use:

- Non–side-effectful tool → allow, no row written.
- Side-effectful tool + `task.auto_execute=True` → allow; write `pending_action(state=auto_executed)`
  and publish an `action.auto_executed` SSE event for transparency.
- Side-effectful tool + `task.auto_execute=False` → deny; write `pending_action(state=awaiting)`,
  flip task to `BLOCKED`, publish `action.awaiting`. The executor session is resumed after the
  user approves or rejects.

The "side-effectful" set is an allowlist by fully-qualified tool name, with a suffix heuristic
for unknown variants. Tools that *write* to RAG/memory are deliberately not gated — the memory
extractor writes many notes per DONE and gating those would flood the approval queue.

## Memory injection

`app/agent/memory_injector.py::for_role()` runs before every agent `query()`. It extracts
keywords + email addresses from the task/message context, retrieves top memory notes + RAG hits,
and inlines them as `<memory_notes>`, `<people>`, `<workflows>`, and `<institutional_context>`
blocks appended to the system prompt. The agent never has to *remember* to query memory — it's
already in the prompt. Tools (`memory_read`, `person_get`, `rag_query`) remain available for
targeted lookups the agent does decide to perform.

## Skill composition

A skill's frontmatter may declare `uses_skills: [child-a, child-b]`. The loader persists that
into `skill_registry.uses_skills_json` and validates every child slug exists (warnings land in
`last_error`). On read, `get_with_links()` / `get_registry()` compute the `used_by` reverse
index across all rows.

When the executor runs a composite skill, it resolves the children (BFS, depth-3 cap), inlines
their bodies into the parent prompt as `--- child: <slug> ---` sections, and unions their
`allowed_tools` into the `ClaudeAgentOptions.allowed_tools`. Approvals stay scoped to the parent
task id, so side-effectful calls made "on behalf of" a child still route through the parent's
approval queue. See `docs/skills_how_to_add.md` for authoring conventions.

## SSE transport

`app/agent/events.py` is an in-process pub/sub backed by a `queue.Queue` per subscriber. Every
`publish(kind, payload)` also writes to `event_log` (deterministic replay). `app/api/sse.py`
exposes `/events` via `sse-starlette`. Event kinds:

- `task.updated` — state transitions.
- `inbox.new` — a new `ingested_message` arrived.
- `action.awaiting` / `action.auto_executed` — approval queue activity.
- `side_effect.recorded` — durable side effect written.
- `skill.registered` — loader saw a new/changed skill.
- `ingest.finished` — an ingest source completed.
- `ready` / `heartbeat` — connection liveness.

EventSource cannot send custom headers, so the frontend passes the api key as
`/events?api_key=...`. `app/api/deps.py::require_api_key` accepts either the header or the
query param.

## Processes

The worker and the API run in two separate processes that share the same SQLite DB through WAL
mode. The worker owns APScheduler: ingest pollers, task pump (30s), monitor (60s), skill
reload (60s), and per-skill cron jobs registered dynamically. The API serves HTTP + SSE, runs
`init_db` + `seed_all` on lifespan-startup, and publishes to the same event bus the worker
writes into.
