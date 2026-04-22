import { Link } from "react-router-dom";

export function SkillLinkChip({
  slug,
  direction,
}: {
  slug: string;
  direction: "uses" | "used_by";
}): JSX.Element {
  const label = direction === "uses" ? "uses" : "used by";
  return (
    <Link
      to={`/skills/${slug}`}
      className="inline-flex items-center gap-1.5 rounded-sm border border-amber-400/30 bg-amber-400/5 px-2 py-0.5 text-2xs font-mono text-amber-200 hover:border-amber-400/60"
      title={`${label} → ${slug}`}
    >
      <LinkIcon />
      {slug}
    </Link>
  );
}

function LinkIcon() {
  return (
    <svg width="10" height="10" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round">
      <path d="M6 9a2.5 2.5 0 0 0 3.5 0l2-2a2.5 2.5 0 1 0-3.5-3.5l-.5.5" />
      <path d="M10 7a2.5 2.5 0 0 0-3.5 0l-2 2a2.5 2.5 0 1 0 3.5 3.5l.5-.5" />
    </svg>
  );
}
