# Adding a skill

A skill is one directory under `skills/<slug>/` containing a single `SKILL.md` file.
The loader (`app/skills/loader.py`) reads it on boot, every 60 seconds, and whenever the
filesystem watcher (`app/skills/watcher.py`) notices a change.

## Frontmatter reference

| key | type | required | meaning |
| --- | --- | --- | --- |
| `name` | string | yes | Human-readable name (usually equal to the slug). |
| `description` | string | yes | One sentence. Shown in the skills list, chat proposals, and triage prompts. |
| `schedule` | cron string | no | If set, APScheduler fires the skill on this cadence and `enqueue_scheduled(slug)` creates a task. |
| `no_permission` | bool | no | If `true`, tasks launched from this skill start with `auto_execute=True` — side-effectful tools bypass the approval queue but are still logged in `pending_action(state=auto_executed)`. Use for safe informational tasks (imessage/slack pings), never for sending email. |
| `notify_channel` | enum | no | Informational hint: `imessage`, `slack`, `email`, or null. |
| `allowed_tools` | list[string] | no | Minimum tool set the executor needs. Bare names (`rag_query`) route to rag/memory/taskctl; dotted names (`gmail.send_email`) expand to `mcp__gmail__send_email`. |
| `uses_skills` | list[string] | no | Child skills this one composes. See "Composition" below. |
| `inputs_schema` | JSON Schema | no | What inputs the skill expects (e.g., `{thread_id, duration_minutes}`). |

The body (everything after the closing `---`) is the authoritative system prompt the executor
reads when the skill runs. Write it in imperative voice.

## Two worked examples

### 1. Reactive, approval-gated

`skills/draft-email-reply/SKILL.md`:

```yaml
---
name: draft-email-reply
description: Draft a reply to a specific Gmail thread in Kevin's voice, gated behind approval.
allowed_tools:
  - rag_query
  - memory_read
  - person_get
  - gmail.get_thread
  - gmail.create_draft
  - gmail.send_email
inputs_schema:
  type: object
  required: [thread_id]
  properties:
    thread_id: { type: string }
    instruction: { type: string }
---

1. `gmail.get_thread(thread_id)` to load the thread.
2. `person_get(sender_email)` — if unknown, `taskctl.request_human_context(...)`.
3. Draft ≤ 120 words in Kevin's voice.
4. `gmail.create_draft(...)` — approval-gated.
5. Only `gmail.send_email` if instruction explicitly says to send.
6. `taskctl.mark_done("drafted reply to <name>")`.
```

What happens on execution:

1. Planner picks this skill (or was told to by triage).
2. Executor's system prompt is the persona + the skill body + memory context.
3. When the model calls `gmail.create_draft`, the approval gate creates a `pending_action` and
   flips the task to `BLOCKED` (since `auto_execute=False`).
4. Kevin approves via the Awaiting Review section on the Tasks page.
5. The executor resumes; the SDK session id is reused so no context is lost.

### 2. Scheduled, autonomous

`skills/daily-briefing/SKILL.md` (truncated; see source for full body):

```yaml
---
name: daily-briefing
description: Summarize inbox highlights and text Kevin at 11am.
schedule: "0 11 * * *"
no_permission: true
notify_channel: imessage
allowed_tools: [rag_query, memory_read, gmail.list_unread, gmail.get_thread, imessage.send_imessage]
---

... body ...
```

On boot the scheduler registers a cron job (`CronTrigger.from_crontab("0 11 * * *")`) keyed by
slug. At 11am `enqueue_scheduled("daily-briefing")` creates a `SCHEDULED` task with
`auto_execute=True`. The task pump flips it to `READY` → `RUNNING`. `imessage.send_imessage`
normally requires approval, but `auto_execute=True` allows it (and logs `auto_executed`). The
task ends with `taskctl.mark_done(...)` → `DONE`.

## Composition (`uses_skills`)

The "parent" skill names its children by slug:

```yaml
uses_skills:
  - draft-email-reply
  - schedule-event
```

### On write (loader)

- Children are validated: unknown slugs don't block registration but land in
  `skill_registry.last_error` with a warning, and the Skills page shows a red "error" pill.
- `used_by` is not stored — it's computed on read from every row's `uses_skills_json`.

### On read (API)

- `GET /skills` and `GET /skills/{slug}` both return `uses` (from frontmatter) and `used_by`
  (reverse index).

### On execution (executor)

- `executor._resolve_children(parent_slug)` does a depth-limited BFS walk (max depth 3) and
  returns the resolved children.
- The parent prompt gets an appended section:

  ```
  --- child: draft-email-reply — Draft a reply … ---
  <child body>
  --- child: schedule-event — Find a free slot … ---
  <child body>
  ```

- The child `allowed_tools` are unioned into the parent's `allowed_tools`, so the executor has
  permission to use anything a child needs.
- Approvals are scoped to the parent `task.id` — this matters because side effects and the
  pending-action queue all filter by task, so a composite skill reads like a single ordered
  task on the frontend rather than a tree of subtasks.

### On the frontend

- `SkillsPage` detail panel renders `uses` and `used_by` arrays as `SkillLinkChip`s — clicking
  one navigates to the referenced skill.

## Chat-driven synthesis

Kevin describes a new workflow in the chat page. The chat role may emit an `action` event with
`kind="propose_skill"` and a `SkillSpec` payload. The frontend renders `SkillProposalModal`
pre-filled with the proposal (including `uses_skills`). On confirm, the frontend POSTs
`/chat/confirm-skill` with the spec; the backend calls `skill_loader.write_skill()` which
writes the SKILL.md file. The filesystem watcher picks up the new file in ≤ 1 second, parses
it, and fires the `skill.registered` SSE event. If the new skill declares a `schedule`, the
APScheduler callback registers a cron job for it immediately.
