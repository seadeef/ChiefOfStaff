import { NavLink, Outlet, Route, Routes } from "react-router-dom";

import { useSSEInvalidation } from "@/hooks/useSSE";
import { ChatPage } from "@/pages/ChatPage";
import { InboxPage } from "@/pages/InboxPage";
import { MemoryPage } from "@/pages/MemoryPage";
import { SettingsPage } from "@/pages/SettingsPage";
import { SideEffectsPage } from "@/pages/SideEffectsPage";
import { SkillsPage } from "@/pages/SkillsPage";
import { TasksPage } from "@/pages/TasksPage";

const NAV_ITEMS: { to: string; label: string; icon: JSX.Element }[] = [
  { to: "/", label: "Tasks", icon: <IconTasks /> },
  { to: "/inbox", label: "Inbox", icon: <IconInbox /> },
  { to: "/side-effects", label: "Side Effects", icon: <IconBolt /> },
  { to: "/memory", label: "Memory", icon: <IconMemory /> },
  { to: "/skills", label: "Skills", icon: <IconSkill /> },
  { to: "/chat", label: "Chat", icon: <IconChat /> },
  { to: "/settings", label: "Settings", icon: <IconGear /> },
];

export function App(): JSX.Element {
  useSSEInvalidation();

  return (
    <Routes>
      <Route element={<Shell />}>
        <Route index element={<TasksPage />} />
        <Route path="inbox" element={<InboxPage />} />
        <Route path="side-effects" element={<SideEffectsPage />} />
        <Route path="memory" element={<MemoryPage />} />
        <Route path="skills" element={<SkillsPage />} />
        <Route path="skills/:slug" element={<SkillsPage />} />
        <Route path="chat" element={<ChatPage />} />
        <Route path="settings" element={<SettingsPage />} />
      </Route>
    </Routes>
  );
}

function Shell(): JSX.Element {
  return (
    <div className="flex min-h-screen">
      <aside className="w-56 shrink-0 border-r border-ink-800 bg-ink-950/80 p-4">
        <div className="mb-6 flex items-center gap-2">
          <div className="h-6 w-6 rounded-sm bg-amber-300" />
          <div>
            <div className="text-sm font-semibold text-ink-100">OpenClaw</div>
            <div className="text-2xs uppercase tracking-[0.2em] text-ink-500">evp console</div>
          </div>
        </div>
        <nav className="space-y-0.5">
          {NAV_ITEMS.map((n) => (
            <NavLink
              key={n.to}
              end={n.to === "/"}
              to={n.to}
              className={({ isActive }) =>
                `nav-link flex items-center gap-2 ${isActive ? "nav-link-active" : ""}`
              }
            >
              <span className="text-ink-400">{n.icon}</span>
              {n.label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <main className="flex-1 overflow-x-hidden bg-ink-950 text-ink-100">
        <div className="mx-auto max-w-6xl px-8 py-6">
          <Outlet />
        </div>
      </main>
    </div>
  );
}

function IconBase({ children }: { children: React.ReactNode }) {
  return (
    <svg
      width="14"
      height="14"
      viewBox="0 0 16 16"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {children}
    </svg>
  );
}

function IconTasks() {
  return (
    <IconBase>
      <rect x="2" y="3" width="12" height="2" rx="0.5" />
      <rect x="2" y="7" width="9" height="2" rx="0.5" />
      <rect x="2" y="11" width="6" height="2" rx="0.5" />
    </IconBase>
  );
}
function IconInbox() {
  return (
    <IconBase>
      <path d="M2 9v3a1 1 0 0 0 1 1h10a1 1 0 0 0 1-1V9" />
      <path d="M2 9l2-5h8l2 5" />
      <path d="M5 9h6" />
    </IconBase>
  );
}
function IconBolt() {
  return (
    <IconBase>
      <path d="M9 2 3 9h4l-1 5 6-7H8z" />
    </IconBase>
  );
}
function IconMemory() {
  return (
    <IconBase>
      <circle cx="8" cy="8" r="5" />
      <path d="M8 3v10M3 8h10" />
    </IconBase>
  );
}
function IconSkill() {
  return (
    <IconBase>
      <circle cx="4" cy="4" r="2" />
      <circle cx="12" cy="4" r="2" />
      <circle cx="8" cy="12" r="2" />
      <path d="M4 6l4 4M12 6l-4 4" />
    </IconBase>
  );
}
function IconChat() {
  return (
    <IconBase>
      <path d="M3 4h10v7H6l-3 2z" />
    </IconBase>
  );
}
function IconGear() {
  return (
    <IconBase>
      <circle cx="8" cy="8" r="2.5" />
      <path d="M8 1v2M8 13v2M1 8h2M13 8h2M3.2 3.2l1.4 1.4M11.4 11.4l1.4 1.4M3.2 12.8l1.4-1.4M11.4 4.6l1.4-1.4" />
    </IconBase>
  );
}
