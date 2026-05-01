import { NavLink, Outlet, Route, Routes, useMatch } from "react-router-dom";

import {
  BoltIcon,
  BrainIcon,
  ChatIcon,
  InboxNavIcon,
  SettingsIcon,
  SkillIcon,
  TaskIcon,
} from "@/components/icons";
import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarProvider,
  SidebarTrigger,
} from "@/components/ui/sidebar";
import { Separator } from "@/components/ui/separator";
import { useSSEInvalidation } from "@/hooks/useSSE";
import { ChatPage } from "@/pages/ChatPage";
import { InboxPage } from "@/pages/InboxPage";
import { MemoryPage } from "@/pages/MemoryPage";
import { SettingsPage } from "@/pages/SettingsPage";
import { SideEffectsPage } from "@/pages/SideEffectsPage";
import { SkillsPage } from "@/pages/SkillsPage";
import { TasksPage } from "@/pages/TasksPage";

type NavItem = {
  to: string;
  label: string;
  Icon: React.ComponentType<{ className?: string }>;
  end?: boolean;
};

const NAV_PRIMARY: NavItem[] = [
  { to: "/", label: "Tasks", Icon: TaskIcon, end: true },
  { to: "/inbox", label: "Inbox", Icon: InboxNavIcon },
  { to: "/chat", label: "Chat", Icon: ChatIcon },
];

const NAV_SECONDARY: NavItem[] = [
  { to: "/skills", label: "Skills", Icon: SkillIcon },
  { to: "/memory", label: "Memory", Icon: BrainIcon },
  { to: "/side-effects", label: "Side Effects", Icon: BoltIcon },
];

const NAV_SYSTEM: NavItem[] = [
  { to: "/settings", label: "Settings", Icon: SettingsIcon },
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
    <SidebarProvider style={{ height: "100svh" } as React.CSSProperties} className="overflow-hidden">
      <AppSidebar />
      <SidebarInset className="!flex !min-h-0 !flex-col overflow-hidden">
        <header className="flex h-14 shrink-0 items-center gap-2 border-b border-border bg-background/70 px-4 backdrop-blur-md">
          <SidebarTrigger className="-ml-1" />
          <Separator orientation="vertical" className="mx-1 h-5" />
          <Breadcrumb />
        </header>
        <main className="min-h-0 flex-1 overflow-y-auto overflow-x-hidden">
          <div className="mx-auto flex h-full w-full max-w-6xl flex-col px-6 py-6 md:px-10 md:py-8">
            <Outlet />
          </div>
        </main>
      </SidebarInset>
    </SidebarProvider>
  );
}

function AppSidebar(): JSX.Element {
  return (
    <Sidebar collapsible="icon">
      <SidebarHeader>
        <div className="flex items-center gap-2 px-2 py-1.5">
          <div className="flex size-8 items-center justify-center rounded-md bg-primary text-primary-foreground">
            <span className="font-mono text-sm font-semibold">◈</span>
          </div>
          <div className="flex flex-col leading-tight group-data-[collapsible=icon]:hidden">
            <span className="text-sm font-semibold">Chief of Staff</span>
            <span className="font-mono text-[0.625rem] uppercase tracking-[0.2em] text-muted-foreground">
              evp console
            </span>
          </div>
        </div>
      </SidebarHeader>

      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupLabel>Flow</SidebarGroupLabel>
          <SidebarGroupContent>
            <NavGroup items={NAV_PRIMARY} />
          </SidebarGroupContent>
        </SidebarGroup>

        <SidebarGroup>
          <SidebarGroupLabel>Knowledge</SidebarGroupLabel>
          <SidebarGroupContent>
            <NavGroup items={NAV_SECONDARY} />
          </SidebarGroupContent>
        </SidebarGroup>

        <SidebarGroup className="mt-auto">
          <SidebarGroupContent>
            <NavGroup items={NAV_SYSTEM} />
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>
    </Sidebar>
  );
}

function NavGroup({ items }: { items: NavItem[] }): JSX.Element {
  return (
    <SidebarMenu>
      {items.map((item) => (
        <NavItemRow key={item.to} item={item} />
      ))}
    </SidebarMenu>
  );
}

function NavItemRow({ item }: { item: NavItem }): JSX.Element {
  const match = useMatch(item.end ? { path: item.to, end: true } : `${item.to}/*`);
  return (
    <SidebarMenuItem>
      <SidebarMenuButton asChild isActive={!!match} tooltip={item.label}>
        <NavLink to={item.to} end={item.end}>
          <item.Icon />
          <span>{item.label}</span>
        </NavLink>
      </SidebarMenuButton>
    </SidebarMenuItem>
  );
}

function Breadcrumb(): JSX.Element {
  return (
    <div className="flex items-center gap-2 font-mono text-[0.6875rem] uppercase tracking-[0.22em] text-muted-foreground">
      <span>workspace</span>
      <span className="text-muted-foreground/50">/</span>
      <span className="text-foreground">kevin</span>
    </div>
  );
}
