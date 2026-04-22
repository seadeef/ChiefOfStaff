export type TaskState =
  | "PENDING"
  | "SCHEDULED"
  | "HUMAN_INPUT_REQUIRED"
  | "READY"
  | "RUNNING"
  | "BLOCKED"
  | "MONITORING"
  | "DONE"
  | "CANCELLED"
  | "FAILED";

export interface Task {
  id: string;
  title: string;
  rationale: string | null;
  state: TaskState;
  kind: "oneshot" | "skill" | "scheduled";
  skill_name: string | null;
  plan: Record<string, unknown>;
  input: Record<string, unknown>;
  priority: number;
  order_index: number;
  scheduled_for: string | null;
  recurrence_cron: string | null;
  next_run_at: string | null;
  deadline: string | null;
  needs_context: string[];
  context_answers: Record<string, string>;
  monitor: Record<string, unknown>;
  auto_execute: boolean;
  origin: "triage" | "chat" | "schedule" | "manual";
  source_message_id: string | null;
  error: string | null;
  created_at: string;
  updated_at: string;
}

export interface TaskSections {
  auto_running: Task[];
  review: Task[];
  upcoming: Task[];
  running: Task[];
  done: Task[];
}

export interface IngestedMessage {
  id: string;
  source: string;
  source_id: string;
  thread_key: string | null;
  sender: string | null;
  sender_display: string | null;
  recipients: string[];
  subject: string | null;
  body_text: string | null;
  received_at: string | null;
  triage_state: string;
  markdown_path: string | null;
  rag_doc_id: string | null;
}

export interface PendingAction {
  id: string;
  task_id: string;
  step_id: string | null;
  tool_name: string;
  payload: Record<string, unknown>;
  preview_text: string | null;
  state: "awaiting" | "approved" | "rejected" | "executed" | "auto_executed";
  auto_executed: boolean;
  resolved_at: string | null;
  created_at: string;
}

export interface SideEffect {
  id: string;
  task_id: string | null;
  step_id: string | null;
  kind: string;
  external_id: string | null;
  summary: string | null;
  payload: Record<string, unknown>;
  occurred_at: string;
  reversible: boolean;
  undo_payload: Record<string, unknown>;
  undone_at: string | null;
}

export interface Skill {
  slug: string;
  path: string;
  frontmatter: Record<string, unknown>;
  body_hash: string;
  source: "builtin" | "user_taught";
  schedule_cron: string | null;
  auto_execute_default: boolean;
  uses_skills: string[];
  last_error: string | null;
  registered_at: string | null;
  uses: string[];
  used_by: string[];
}

export interface SkillDetail extends Skill {
  body: string;
}

export interface MemoryNote {
  id: string;
  topic: string;
  content: string;
  tags: string[];
  related_person_ids: string[];
  source_task_id: string | null;
  source_message_id: string | null;
  pinned: boolean;
  importance: number;
  created_at: string;
  updated_at: string;
}

export interface Person {
  id: string;
  canonical_email: string;
  aliases: string[];
  display_name: string | null;
  role: string | null;
  org: string | null;
  notes: string | null;
  importance: number;
  created_at: string;
  updated_at: string;
}

export interface Workflow {
  id: string;
  name: string;
  description: string | null;
  trigger_hints: string[];
  steps: Record<string, unknown>[];
  success_count: number;
  failure_count: number;
  created_at: string;
  updated_at: string;
}

export interface SkillProposalPayload {
  slug: string;
  name: string;
  description: string;
  schedule_cron?: string | null;
  no_permission?: boolean;
  notify_channel?: string | null;
  allowed_tools?: string[];
  uses_skills?: string[];
  inputs_schema?: Record<string, unknown>;
  body: string;
}

export interface Info {
  user: { email: string; name: string; tz: string };
  rag_chunks: number;
  skill_count: number;
  models: { default: string; planner_hi: string; synth: string; chat: string };
}
