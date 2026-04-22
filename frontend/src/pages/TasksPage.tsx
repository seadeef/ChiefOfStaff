import { AutoRunningBanner } from "@/components/AutoRunningBanner";
import { RecentList } from "@/components/RecentList";
import { ReviewQueue } from "@/components/ReviewQueue";
import { UpcomingQueue } from "@/components/UpcomingQueue";
import { useAutoRunningActions } from "@/hooks/useActions";
import { useTaskSections } from "@/hooks/useTasks";

export function TasksPage(): JSX.Element {
  const { data, isLoading } = useTaskSections();
  const { data: autoActions } = useAutoRunningActions();

  if (isLoading || !data) {
    return <div className="text-sm text-ink-500">Loading tasks…</div>;
  }

  return (
    <div className="space-y-8">
      <header>
        <h1 className="text-xl font-semibold text-ink-100">Tasks</h1>
        <p className="text-sm text-ink-500">
          Queue managed by the triage/planner/executor loop.
        </p>
      </header>
      <AutoRunningBanner
        tasks={data.auto_running ?? []}
        actions={autoActions?.items ?? []}
      />
      <ReviewQueue tasks={data.review ?? []} />
      <UpcomingQueue tasks={data.upcoming ?? []} />
      <RecentList
        tasks={[...(data.running ?? []), ...(data.done ?? [])].slice(0, 20)}
      />
    </div>
  );
}
