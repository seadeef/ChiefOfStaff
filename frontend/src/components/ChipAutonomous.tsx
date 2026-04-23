import { Badge } from "@/components/ui/badge";
import { AlertGlyphIcon, CheckCircleIcon } from "@/components/icons";

export function ChipAutonomous({ auto }: { auto: boolean }): JSX.Element {
  if (auto) {
    return (
      <Badge
        variant="secondary"
        className="border-transparent bg-emerald-500/15 text-emerald-200 font-mono text-[0.625rem] uppercase tracking-[0.12em]"
      >
        <CheckCircleIcon data-icon="inline-start" />
        autonomous
      </Badge>
    );
  }
  return (
    <Badge
      variant="outline"
      className="font-mono text-[0.625rem] uppercase tracking-[0.12em] text-muted-foreground"
    >
      <AlertGlyphIcon data-icon="inline-start" />
      review required
    </Badge>
  );
}
