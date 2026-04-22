import { useQuery } from "@tanstack/react-query";

import { InfoAPI } from "@/api/client";

export function SettingsPage(): JSX.Element {
  const { data } = useQuery({ queryKey: ["info"], queryFn: InfoAPI.info });

  return (
    <div>
      <header className="mb-5">
        <h1 className="text-xl font-semibold text-ink-100">Settings</h1>
      </header>
      <div className="grid grid-cols-2 gap-5">
        <Panel title="user">
          {data ? (
            <ul className="space-y-1 text-sm">
              <Row k="email" v={data.user.email} />
              <Row k="name" v={data.user.name} />
              <Row k="tz" v={data.user.tz} />
            </ul>
          ) : (
            <div className="text-sm text-ink-500">loading…</div>
          )}
        </Panel>
        <Panel title="models">
          {data ? (
            <ul className="space-y-1 text-sm">
              <Row k="default" v={data.models.default} />
              <Row k="planner_hi" v={data.models.planner_hi} />
              <Row k="synth" v={data.models.synth} />
              <Row k="chat" v={data.models.chat} />
            </ul>
          ) : null}
        </Panel>
        <Panel title="corpus">
          {data ? (
            <ul className="space-y-1 text-sm">
              <Row k="rag chunks" v={String(data.rag_chunks)} />
              <Row k="skills registered" v={String(data.skill_count)} />
            </ul>
          ) : null}
        </Panel>
        <Panel title="auth">
          <p className="text-sm text-ink-400">
            API key comes from the frontend <code className="mono">.env</code>
            (<code className="mono">VITE_API_KEY</code>) and is passed as{" "}
            <code className="mono">x-api-key</code> on requests and as{" "}
            <code className="mono">?api_key=</code> on EventSource connections.
          </p>
        </Panel>
      </div>
    </div>
  );
}

function Panel({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="card">
      <div className="section-heading">{title}</div>
      {children}
    </div>
  );
}

function Row({ k, v }: { k: string; v: string }) {
  return (
    <li className="flex gap-3 items-baseline">
      <span className="w-32 text-2xs font-mono uppercase tracking-wider text-ink-500">
        {k}
      </span>
      <span className="flex-1 break-all text-ink-200">{v}</span>
    </li>
  );
}
