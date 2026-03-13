# acm-openclaw

ACM at UCLA EVP agentic pipeline. Ingest (Gmail / Drive / Slack / iMessage) → local RAG over
institutional knowledge → triage LLM decides skip / answer / task → tasks land in a human-in-the-loop
frontend with ground-truth source verbatim and a one-sentence AI "what"/"why" → approval-gated tool
execution via skills → side-effect log → long-term memory. Chat page can synthesize new skills on the
fly; each skill carries its own schedule.

Reasoning core is the Claude Agent SDK. Outer state machine is a lightweight SQLite task queue.

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # fill in ANTHROPIC_API_KEY at minimum
python scripts/bootstrap_db.py  # creates data/app.db and seeds user + builtin skills
./run_dev.sh                    # api :8000 + worker + frontend :5173
```

Without Google / Slack / iMessage credentials the corresponding MCP servers return stubs, so the full
loop (triage → task → approval → stub-tool → side_effect → DONE) still exercises end-to-end.

## Layout

```
app/               main python package — config, db, agent, rag, memory, ingest, worker, api
mcp_servers/       MCP tool servers (rag, gmail, gcal, gdrive, slack, imessage, memory, taskctl)
.claude/           CLAUDE.md persona + skills/<slug>/SKILL.md
data/              runtime state (sqlite, chromadb, cached tokens, ingested markdown)
frontend/          Vite + React + TS + Tailwind
scripts/           bootstrap_db, fetch_google_tokens, fetch_slack_token, reindex_rag, smoke_test
tests/             pytest smoke coverage
docs/              architecture notes, skill how-to, tool cheatsheet
```

## Key pieces

- **Triage** — one Claude call per new ingested message; outputs `{decision, task_title, task_rationale, ...}`.
- **Planner / Executor** — session-resumable Claude queries. Planner chooses a skill or builds a oneshot;
  Executor drives the tools with `canUseTool` gating. Side-effectful tools require human approval
  unless `task.auto_execute=True`.
- **Skills** — `.claude/skills/<slug>/SKILL.md` with YAML frontmatter (`schedule`, `no_permission`,
  `notify_channel`, `allowed_tools`, `inputs_schema`). Loader parses on boot + every 60s + fs-watch;
  `schedule` frontmatter auto-registers an APScheduler cron.
- **Chat-driven skill synthesis** — user describes a workflow in chat; synthesizer agent writes a new
  SKILL.md; a confirm modal gates the write; loader hot-reloads it.
- **Memory** — two-layer: proactive injection into every role prompt + reactive `memory.*` tools.
- **Local RAG** — ChromaDB + `sentence-transformers/all-MiniLM-L6-v2`. No API calls for embeddings.
- **Side-effect log** — every mutation (email sent, event created, doc made, slack posted, imessage
  sent, memory written) lands in `side_effect` and renders in the `/side-effects` page with undo.

See `docs/architecture.md` for the long-form tour and `docs/skills_how_to_add.md` for authoring skills.
