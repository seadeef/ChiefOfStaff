<div align="center">

# Chief of Staff

**A local-first AI chief of staff that triages your inbox, drafts your work, and executes only when you sign off.**

Gmail · Google Calendar · Google Drive · Slack · iMessage → one approval queue.

</div>

---

## Why I built this

I'm the EVP of [UCLA ACM](https://www.uclaacm.com/) — ~300 officers, ~3,500 members — which means a steady firehose of introductions, sponsor threads, and approvals across four inboxes. Pattern-matching the same handful of situations all day is ideal agent work, as long as the agent doesn't send anything on my behalf without me seeing it first.

I started on [OpenClaw](https://github.com/openclaw/openclaw) — local-first, Markdown-backed skills, multi-platform chat agent, with its own RAG index and ingestion loops. The plumbing is solid; what I needed was a different *shape* on top of it:

- **A queue, not a thread.** OpenClaw's primary surface is chat. When 100+ messages arrive across Gmail / Slack / calendar / Drive in a day, I want a queue view with explicit states (skip / answer / task) and a card per task — not a conversation where I ask the bot one thing at a time. The triage decision should be the unit of UI, not the message.
- **An explicit approval gate, not a prompt-level rule.** OpenClaw can send email and run shell commands; the safety lives in the system prompt. Sending on behalf of "UCLA ACM EVP" warrants a visible UI confirmation — tool name, full payload preview, approve/deny — backed by a `canUseTool` interceptor, not by trust in instructions.
- **A side-effect log with per-action undo.** Every outbound mutation lands in a structured log with enough context to reverse it. That's a workflow-app concern more than a chat-agent concern, so it lives in the database schema rather than as an emergent behavior.

Chief of Staff is narrower on purpose: a web UI built around the **triage → review → approve** loop, sitting on top of the same kind of local-first agent infrastructure OpenClaw popularized. OpenClaw is the general framework; this is the specialized workflow app.

The domain here is managing a large organization, but nothing is ACM- or school-club-specific. Point the ingestion at any set of accounts, describe your workflows in chat, and the same loop runs for a consultancy, a sales pipeline, or your own life.

---

## What it does

Every new email, calendar invite, Slack DM, Drive share, and iMessage gets read by a small triage model that decides one of three things:

- **Skip it** — noise, newsletters, ambient chatter.
- **Answer it** — draft a reply grounded in a local RAG index over everything it's ever seen.
- **Task it** — open a card with the verbatim source, a one-sentence *what* and *why*, and the tools the agent wants to use.

Tasks don't run until you approve them. Skills — reusable workflows stored as Markdown files — can be proposed from chat in plain English and hot-loaded without restarting. Everything the assistant mutates in the outside world lands in an undoable side-effect log.

It runs entirely on your laptop. The only outbound call is to the Claude API.

---

## The loop, in pictures

### 1. Inbox — every channel, one feed

<!--
docs/screenshots/inbox.png
Split-pane view of /inbox:
  - LEFT column: scrollable list of InboxItem rows. Each row shows source (gmail/gcal/slack/etc.) ·
    triage_state (task_created / pending / skipped) · relative timestamp, then subject and sender.
    Try to show ~6 items with a mix of sources and states.
  - RIGHT pane: one message selected, showing its source badge, triage state, subject, sender, and
    the verbatim body below a separator.
Wide window.
-->
<p align="center">
  <img src="docs/screenshots/inbox.png" alt="Unified inbox, split-pane with selected message" width="900">
</p>

Everything the agent ingests shows up here with its triage state attached. The right pane is always the ground truth — no paraphrasing between you and what the sender actually wrote.

### 2. Tasks — the agent's work, gated on approval

<!--
docs/screenshots/tasks.png
Full /tasks page showing the sections in order:
  - AutoRunningBanner at top (skills running on their own schedule)
  - ReviewQueue with 2-4 tasks awaiting human approval
  - UpcomingQueue below
  - RecentList at the bottom (running + done)
Try to have at least one task card expanded/selected so its AI summary and action buttons are visible.
-->
<p align="center">
  <img src="docs/screenshots/tasks.png" alt="Tasks page with review queue, upcoming, and recent" width="900">
</p>

Planner picks a skill (or builds a oneshot), Executor proposes the tool calls, and the card sits here until you approve or deny.

### 3. Approval — nothing ships without you

<!--
docs/screenshots/approval.png
ApprovalModal open over the tasks page. The modal should show:
  - The proposed tool name (e.g. gmail.send, calendar.create_event)
  - The full payload the agent wants to execute (to/subject/body, or event details)
  - Approve and Deny buttons
Capture just the modal with a bit of background blur — ~700-800px wide is fine.
-->
<p align="center">
  <img src="docs/screenshots/approval.png" alt="Approval modal with proposed tool call" width="700">
</p>

The `canUseTool` gate: side-effectful tools require human approval unless the task is explicitly marked auto-execute.

### 4. Chat — describe a workflow, ship a skill

<!--
docs/screenshots/chat.png
The /chat page mid-conversation, ending with the assistant having created a skill.
The capture should show:
  - 3-5 turns of natural dialogue where Kevin describes a recurring workflow
    (e.g. "every time a sponsor confirms a tier I have to send an invoice in our PO format…")
  - One inline expandable `tool` card from a `rag.search` call (showing institutional
    knowledge being retrieved — PO template, treasurer workflow, prior invoice)
  - One inline expandable `skill created` card at the end, with the synthesized SKILL.md
    visible (slug, schedule_cron, allowed_tools, body excerpt)
The skill card replaces the older modal flow — synthesis happens inline in the conversation,
which is what this screenshot needs to convey.
-->
<p align="center">
  <img src="docs/screenshots/chat.png" alt="Chat with inline tool-call and skill-creation cards" width="900">
</p>

The chat surface is for one-off questions, queueing tasks, and authoring new skills. When you describe a recurring workflow, the agent grounds the design in your institutional knowledge via `rag.search` (visible inline as an expandable tool card), drafts a SKILL.md, and ships the synthesized skill as an inline `skill created` card you can expand to inspect the full frontmatter and body. Confirming the skill writes it to `skills/<slug>/SKILL.md`; the loader hot-reloads it and (if scheduled) auto-registers an APScheduler cron.

### 5. Skills — reusable, composable, schedulable

<!--
docs/screenshots/skills.png
Split-pane /skills page:
  - LEFT: list of SkillCards (name, short description, maybe a schedule badge)
  - RIGHT: one skill selected, showing SkillEditor — the YAML frontmatter fields and the markdown body.
Pick a skill that uses `uses_skills` composition if you have one, so the skill-to-skill linking is visible.
-->
<p align="center">
  <img src="docs/screenshots/skills.png" alt="Skills page with list and editor" width="900">
</p>

Skills are Markdown files — YAML frontmatter for `schedule`, `allowed_tools`, `inputs_schema`, `uses_skills`, and a prose body the agent reads as instructions. A filesystem watcher hot-reloads them; `schedule` auto-registers an APScheduler cron.

### 6. Memory — notes, people, workflows

<!--
docs/screenshots/memory.png
/memory page with the Notes tab active. Show several MemoryPanel entries (the tab count badges
should be visible too, so you can tell there's also People and Workflows).
-->
<p align="center">
  <img src="docs/screenshots/memory.png" alt="Memory page with notes, people, and workflows tabs" width="900">
</p>

Two-layer memory: proactive injection into every role prompt, plus reactive `memory.*` tools the agent can call. Tabs separate plain notes, extracted people, and recurring workflows.

### 7. Side-effects — an undo log for your assistant

<!--
docs/screenshots/side-effects.png
/side-effects page with the table populated. Show the kind filter dropdown (top-right) and a few
rows across different kinds — email_sent, event_created, memory_written, etc. Each row has an
undo button on the right.
-->
<p align="center">
  <img src="docs/screenshots/side-effects.png" alt="Side-effects log with undo" width="900">
</p>

Every external mutation is recorded with enough context to undo.

---

## How it works

```
┌─────────────┐   ┌────────────┐   ┌─────────────┐   ┌──────────────┐   ┌──────────┐
│   INGEST    │──▶│   TRIAGE   │──▶│  PLANNER /  │──▶│  APPROVAL    │──▶│  TOOLS   │
│ gmail · gcal│   │  (claude)  │   │  EXECUTOR   │   │  (you)       │   │  (mcp)   │
│ gdrive·slack│   │ skip/ans/  │   │  picks skill│   │              │   │ emails,  │
│  imessage   │   │ task       │   │  or oneshot │   │              │   │ events…  │
└─────────────┘   └─────┬──────┘   └──────┬──────┘   └──────┬───────┘   └────┬─────┘
                        │                 │                 │                │
                        ▼                 ▼                 ▼                ▼
                  ┌─────────────────────────────────────────────────────────────┐
                  │   SQLite task queue  ·  ChromaDB RAG  ·  memory  ·  log     │
                  └─────────────────────────────────────────────────────────────┘
```

- **Reasoning core** — Claude Agent SDK. Triage, planner, and executor are separate session-resumable Claude queries.
- **Skills** — Markdown files with YAML frontmatter (`schedule`, `allowed_tools`, `inputs_schema`, `uses_skills`). Loader parses on boot + every 60s + fs-watch; schedules auto-register as APScheduler crons.
- **Tools** — exposed via local MCP servers (Gmail, GCal, GDrive, Slack, iMessage, RAG, memory, task control). Side-effectful tools are gated by `canUseTool`.
- **RAG** — ChromaDB + `sentence-transformers/all-MiniLM-L6-v2`. Embeddings computed locally; no API calls for retrieval.
- **Memory** — proactive injection into every role prompt, plus reactive `memory.*` tools.
- **Side-effect log** — every external mutation is recorded with enough context to undo.

---

## Stack

**Backend:** Python · FastAPI · APScheduler · SQLite · ChromaDB · Claude Agent SDK · MCP
**Frontend:** Vite · React · TypeScript · Tailwind · shadcn/ui
**Integrations:** Gmail API · Google Calendar API · Google Drive API · Slack (via slackdump) · iMessage (local sqlite)

---

## Running locally

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # ANTHROPIC_API_KEY required
python scripts/bootstrap_db.py  # creates data/app.db + seeds builtin skills
./run_dev.sh                    # api :8000 · worker · frontend :5173
```

`./run_dev.sh --debug` tails per-call agent traces to the terminal. `./run_dev.sh --no-auto` runs the UI against the database without firing triage or scheduled skills — useful for poking around the UI without burning Anthropic rate-limit tokens. Set `APP_TRIAGE_ALLOWED_SENDERS` in `.env` to restrict which senders the triage queue will accept (`@uclaacm.com,@bloomberg.net,kevin@drymail.com`); empty means everyone.

Without Google / Slack / iMessage credentials the integration MCPs return stubs, so the full loop (ingest → triage → task → approval → tool → side-effect → done) still runs end-to-end.

## Layout

```
app/               python package — config, db, agent, rag, memory, ingest, worker, api
mcp_servers/       MCP tool servers (rag, gmail, gcal, gdrive, slack, imessage, memory, taskctl)
skills/            SKILL.md files — the things the agent knows how to do
frontend/          Vite + React + TS
scripts/           bootstrap_db, fetch_google_tokens, fetch_slack_token, reindex_rag, smoke_test
docs/              architecture notes, skill authoring guide, tool cheatsheet
data/              runtime state (sqlite, chromadb, cached tokens, ingested markdown)
```

See [`docs/architecture.md`](docs/architecture.md) for the long tour and [`docs/skills_how_to_add.md`](docs/skills_how_to_add.md) for authoring skills.
