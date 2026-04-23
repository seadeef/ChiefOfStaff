import { Link } from "react-router-dom";

import { LinkIcon } from "@/components/icons";
import { Badge } from "@/components/ui/badge";

export function SkillLinkChip({
  slug,
  direction,
}: {
  slug: string;
  direction: "uses" | "used_by";
}): JSX.Element {
  const label = direction === "uses" ? "uses" : "used by";
  return (
    <Badge
      asChild
      variant="outline"
      className="font-mono text-[0.6875rem] hover:bg-accent"
    >
      <Link to={`/skills/${slug}`} title={`${label} → ${slug}`}>
        <LinkIcon data-icon="inline-start" />
        {slug}
      </Link>
    </Badge>
  );
}
