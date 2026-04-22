import axios, { AxiosInstance } from "axios";

import type {
  Info,
  IngestedMessage,
  MemoryNote,
  PendingAction,
  Person,
  SideEffect,
  Skill,
  SkillDetail,
  Task,
  TaskSections,
  Workflow,
} from "./types";

export const API_BASE = import.meta.env.VITE_API_BASE || "/api";
export const API_KEY = import.meta.env.VITE_API_KEY || "dev-local-key";

export const http: AxiosInstance = axios.create({
  baseURL: API_BASE,
  headers: { "x-api-key": API_KEY },
});

export const TaskAPI = {
  sections: async (): Promise<TaskSections> =>
    (await http.get<TaskSections>("/tasks/sections")).data,
  list: async (state?: string): Promise<{ items: Task[] }> =>
    (await http.get("/tasks", { params: state ? { state } : undefined })).data,
  get: async (id: string): Promise<Task> => (await http.get(`/tasks/${id}`)).data,
  create: async (body: Partial<Task> & { title: string }): Promise<Task> =>
    (await http.post("/tasks", body)).data,
  patch: async (id: string, body: Record<string, unknown>): Promise<Task> =>
    (await http.patch(`/tasks/${id}`, body)).data,
  cancel: async (id: string): Promise<Task> =>
    (await http.post(`/tasks/${id}/cancel`)).data,
  runNow: async (id: string): Promise<Task> =>
    (await http.post(`/tasks/${id}/run-now`)).data,
  provideContext: async (id: string, answers: Record<string, string>): Promise<Task> =>
    (await http.post(`/tasks/${id}/provide-context`, answers)).data,
};

export const InboxAPI = {
  list: async (): Promise<{ items: IngestedMessage[] }> => (await http.get("/inbox")).data,
  get: async (id: string): Promise<IngestedMessage> => (await http.get(`/inbox/${id}`)).data,
};

export const ActionAPI = {
  awaiting: async (): Promise<{ items: PendingAction[] }> =>
    (await http.get("/actions/awaiting")).data,
  autoRunning: async (): Promise<{ items: PendingAction[] }> =>
    (await http.get("/actions/auto-running")).data,
  approve: async (
    id: string,
    payload?: Record<string, unknown>,
  ): Promise<PendingAction> =>
    (await http.post(`/actions/${id}/approve`, { payload })).data,
  reject: async (id: string): Promise<PendingAction> =>
    (await http.post(`/actions/${id}/reject`)).data,
};

export const SkillAPI = {
  list: async (): Promise<{ items: Skill[] }> => (await http.get("/skills")).data,
  get: async (slug: string): Promise<SkillDetail> => (await http.get(`/skills/${slug}`)).data,
  run: async (slug: string): Promise<{ task_id: string }> =>
    (await http.post(`/skills/${slug}/run`)).data,
  patch: async (
    slug: string,
    body: { frontmatter: Record<string, unknown>; body?: string },
  ): Promise<{ ok: boolean }> => (await http.patch(`/skills/${slug}`, body)).data,
  remove: async (slug: string): Promise<{ ok: boolean }> =>
    (await http.delete(`/skills/${slug}`)).data,
};

export const MemoryAPI = {
  notes: async (): Promise<{ items: MemoryNote[] }> =>
    (await http.get("/memory/notes")).data,
  createNote: async (body: Partial<MemoryNote>): Promise<MemoryNote> =>
    (await http.post("/memory/notes", body)).data,
  patchNote: async (id: string, patch: Partial<MemoryNote>): Promise<MemoryNote> =>
    (await http.patch(`/memory/notes/${id}`, patch)).data,
  deleteNote: async (id: string): Promise<{ ok: boolean }> =>
    (await http.delete(`/memory/notes/${id}`)).data,
  people: async (): Promise<{ items: Person[] }> =>
    (await http.get("/memory/people")).data,
  upsertPerson: async (body: Partial<Person>): Promise<Person> =>
    (await http.post("/memory/people", body)).data,
  workflows: async (): Promise<{ items: Workflow[] }> =>
    (await http.get("/memory/workflows")).data,
  upsertWorkflow: async (body: Partial<Workflow>): Promise<Workflow> =>
    (await http.post("/memory/workflows", body)).data,
};

export const SideEffectAPI = {
  list: async (params?: { kind?: string; task_id?: string }): Promise<{ items: SideEffect[] }> =>
    (await http.get("/side-effects", { params })).data,
  undo: async (id: string): Promise<{ ok: boolean }> =>
    (await http.post(`/side-effects/${id}/undo`)).data,
};

export const IngestAPI = {
  status: async () => (await http.get("/ingest/status")).data,
  run: async (source: string) => (await http.post(`/ingest/run/${source}`)).data,
};

export const InfoAPI = {
  info: async (): Promise<Info> => (await http.get("/info")).data,
  health: async () => (await http.get("/health")).data,
};

export const ChatAPI = {
  confirmSkill: async (spec: Record<string, unknown>) =>
    (await http.post("/chat/confirm-skill", { spec })).data,
};
