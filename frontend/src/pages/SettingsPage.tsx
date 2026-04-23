import { useQuery } from "@tanstack/react-query";

import { InfoAPI } from "@/api/client";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

export function SettingsPage(): JSX.Element {
  const { data } = useQuery({ queryKey: ["info"], queryFn: InfoAPI.info });

  return (
    <div className="flex flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight text-foreground">
          Settings
        </h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Runtime configuration and model fingerprints.
        </p>
      </header>

      <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>User</CardTitle>
            <CardDescription>Who the agent is working on behalf of.</CardDescription>
          </CardHeader>
          <CardContent>
            {data ? (
              <Rows
                rows={[
                  ["email", data.user.email],
                  ["name", data.user.name],
                  ["tz", data.user.tz],
                ]}
              />
            ) : (
              <RowSkeletons n={3} />
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Models</CardTitle>
            <CardDescription>Claude models in each role.</CardDescription>
          </CardHeader>
          <CardContent>
            {data ? (
              <Rows
                rows={[
                  ["default", data.models.default],
                  ["planner_hi", data.models.planner_hi],
                  ["synth", data.models.synth],
                  ["chat", data.models.chat],
                ]}
              />
            ) : (
              <RowSkeletons n={4} />
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Corpus</CardTitle>
            <CardDescription>What the agent has indexed.</CardDescription>
          </CardHeader>
          <CardContent>
            {data ? (
              <Rows
                rows={[
                  ["rag chunks", String(data.rag_chunks)],
                  ["skills registered", String(data.skill_count)],
                ]}
              />
            ) : (
              <RowSkeletons n={2} />
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Auth</CardTitle>
            <CardDescription>How the frontend authenticates.</CardDescription>
          </CardHeader>
          <CardContent>
            <p className="text-sm leading-relaxed text-muted-foreground">
              API key comes from the frontend{" "}
              <code className="rounded bg-muted px-1.5 py-0.5 font-mono text-[0.75rem]">
                .env
              </code>{" "}
              (
              <code className="rounded bg-muted px-1.5 py-0.5 font-mono text-[0.75rem]">
                VITE_API_KEY
              </code>
              ) and is passed as{" "}
              <code className="rounded bg-muted px-1.5 py-0.5 font-mono text-[0.75rem]">
                x-api-key
              </code>{" "}
              on requests and as{" "}
              <code className="rounded bg-muted px-1.5 py-0.5 font-mono text-[0.75rem]">
                ?api_key=
              </code>{" "}
              on EventSource connections.
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function Rows({ rows }: { rows: [string, string][] }): JSX.Element {
  return (
    <ul className="flex flex-col gap-2">
      {rows.map(([k, v]) => (
        <li key={k} className="flex items-baseline gap-3">
          <span className="w-32 shrink-0 font-mono text-[0.6875rem] uppercase tracking-[0.14em] text-muted-foreground">
            {k}
          </span>
          <span className="flex-1 break-all font-mono text-[0.8125rem] text-foreground">
            {v}
          </span>
        </li>
      ))}
    </ul>
  );
}

function RowSkeletons({ n }: { n: number }): JSX.Element {
  return (
    <ul className="flex flex-col gap-2">
      {Array.from({ length: n }).map((_, i) => (
        <li key={i} className="flex items-baseline gap-3">
          <Skeleton className="h-3 w-24" />
          <Skeleton className="h-3 flex-1" />
        </li>
      ))}
    </ul>
  );
}
