# MCP tool cheatsheet

Every tool below is exposed by an MCP server under `mcp_servers/<name>/server.py` and registered
by `app/agent/sdk.py::_mcp_servers_spec`. The approval gate
(`app/agent/approvals.py::is_side_effectful`) marks the `gated` column — gated tools require
either manual approval or `task.auto_execute=True`.

## rag

| tool | params | gated | brief |
| --- | --- | --- | --- |
| `rag_query` | `q: string`, `k?: int`, `sources?: string[]` | no | Semantic search over ingested docs + memory mirror. |
| `rag_ingest_file` | `path: string`, `source: string`, `source_ref?: string` | no | Manual re-index of a markdown file. |
| `rag_ingest_dir` | `dir: string`, `source: string` | no | Walk a directory and ingest every `.md`. |

## memory

| tool | params | gated | brief |
| --- | --- | --- | --- |
| `memory_read` | `query?: string`, `tag?: string`, `pinned?: bool`, `limit?: int` | no | Pulls matching `memory_note` rows. |
| `memory_write` | `topic`, `content`, `tags?`, `pinned?`, `importance?` | no | Not gated (extractor writes many); logged to `side_effect(kind=memory_written)`. |
| `person_get` | `email_or_id: string` | no | Person row by email, ulid, or alias. |
| `person_upsert` | `canonical_email`, `display_name?`, `role?`, `org?`, `notes?`, `importance?`, `aliases?` | no | Merge-update a person row. |
| `workflow_get` | `name_or_id: string` | no | Workflow row lookup. |
| `workflow_upsert` | `name`, `description?`, `trigger_hints?`, `steps?` | no | Merge-update a workflow row. |

## taskctl

| tool | params | gated | brief |
| --- | --- | --- | --- |
| `queue_task` | `title`, `rationale?`, `priority?`, `input_json?`, `skill_name?` | no | Insert a PENDING task from an agent. |
| `schedule_task` | `title`, `scheduled_for` ISO, `recurrence_cron?`, `auto_execute?` | no | Insert a SCHEDULED task. |
| `request_human_context` | `questions: string[]`, `reason?` | no | Pause the task; flips state to `HUMAN_INPUT_REQUIRED`. |
| `update_monitor_state` | `condition: string`, `next_check_at?: iso` | no | Set `monitor_json`; transitions to MONITORING on return. |
| `mark_done` | `summary: string` | no | Marks the task DONE; pump then runs memory extractor + recurrence. |

## gmail

| tool | params | gated | brief |
| --- | --- | --- | --- |
| `list_unread` | `since?: iso`, `max_results?: int` | no | Read unread headers. |
| `get_thread` | `thread_id` | no | Full thread payload. |
| `search_threads` | `q: string`, `max_results?: int` | no | Gmail search. |
| `create_draft` | `to`, `subject`, `body`, `thread_id?` | **yes** | Writes a Gmail draft. |
| `send_email` | `to`, `subject`, `body`, `thread_id?`, `cc?` | **yes** | Sends mail; logs `side_effect(kind=email_sent)`. |

## gcal

| tool | params | gated | brief |
| --- | --- | --- | --- |
| `list_events` | `calendar_id?: string`, `time_min?: iso`, `time_max?: iso` | no | Read calendar. |
| `find_free_slots` | `duration_minutes`, `window_start`, `window_end`, `attendees?: string[]` | no | Free/busy intersection. |
| `create_event` | `summary`, `start`, `end`, `attendees?`, `description?` | **yes** | Creates event; `side_effect(kind=event_created, reversible=True)`. |
| `update_event` | `event_id`, `patch` | **yes** | Updates event. |
| `delete_event` | `event_id` | **yes** | Deletes event. |

## gdrive

| tool | params | gated | brief |
| --- | --- | --- | --- |
| `list_files` | `query?: string`, `page_size?` | no | Drive listing. |
| `read_file` | `file_id` | no | Export + fetch text/pdf/sheet content. |
| `create_doc` | `name`, `content`, `folder_id?` | **yes** | New Google Doc; `side_effect(kind=doc_created, reversible=True)`. |
| `create_folder` | `name`, `parent_id?` | **yes** | `side_effect(kind=folder_created, reversible=True)`. |
| `upload_file` | `path`, `mime?`, `folder_id?` | **yes** | Binary upload. |
| `share_file` | `file_id`, `emails`, `role?` | **yes** | Share permissions update. |
| `edit_doc` | `file_id`, `patch` | **yes** | Modify Doc body. |

## slack

| tool | params | gated | brief |
| --- | --- | --- | --- |
| `list_channels` | — | no | Channels Kevin is in. |
| `list_users` | `query?: string` | no | Workspace users. |
| `post_message` | `channel`, `text`, `thread_ts?` | **yes** | Public post; `side_effect(kind=slack_posted)`. |
| `post_dm` | `user`, `text` | **yes** | DM the user (resolved from email or handle). |

## imessage

| tool | params | gated | brief |
| --- | --- | --- | --- |
| `send_imessage` | `to: string`, `body: string` | **yes** | Uses `osascript` + the Messages app; `side_effect(kind=imessage_sent, reversible=False)`. |
