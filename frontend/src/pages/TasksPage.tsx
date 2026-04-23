import { AutoRunningBanner } from "@/components/AutoRunningBanner";
import { RecentList } from "@/components/RecentList";
import { ReviewQueue } from "@/components/ReviewQueue";
import { UpcomingQueue } from "@/components/UpcomingQueue";
import { Skeleton } from "@/components/ui/skeleton";
import { useAutoRunningActions } from "@/hooks/useActions";
import { useTaskSections } from "@/hooks/useTasks";

export function TasksPage(): JSX.Element {
  const { data, isLoading } = useTaskSections();
  const { data: autoActions } = useAutoRunningActions();

  return (
    <div className="flex flex-col gap-10">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight text-foreground">Tasks</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Queue managed by the triage &middot; planner &middot; executor loop.
        </p>
      </header>

      {isLoading || !data ? (
        <div className="flex flex-col gap-4">
          <Skeleton className="h-28 w-full rounded-xl" />
          <Skeleton className="h-40 w-full rounded-xl" />
          <Skeleton className="h-24 w-full rounded-xl" />
        </div>
      ) : (
        <>
          <AutoRunningBanner
            tasks={data.auto_running ?? []}
            actions={autoActions?.items ?? []}
          />
          <ReviewQueue tasks={data.review ?? []} />
          <UpcomingQueue tasks={data.upcoming ?? []} />
          <RecentList
            tasks={[...(data.running ?? []), ...(data.done ?? [])].slice(0, 20)}
          />
        </>
      )}
    </div>
  );
}
