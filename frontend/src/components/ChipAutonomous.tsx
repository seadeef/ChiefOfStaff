export function ChipAutonomous({ auto }: { auto: boolean }): JSX.Element {
  if (auto) {
    return (
      <span className="chip-autonomous">
        <LockOpenIcon />
        autonomous
      </span>
    );
  }
  return (
    <span className="chip-review">
      <LockIcon />
      review required
    </span>
  );
}

function LockIcon() {
  return (
    <svg width="10" height="10" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5">
      <rect x="3" y="7" width="10" height="7" rx="1" />
      <path d="M5 7V5a3 3 0 0 1 6 0v2" />
    </svg>
  );
}
function LockOpenIcon() {
  return (
    <svg width="10" height="10" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5">
      <rect x="3" y="7" width="10" height="7" rx="1" />
      <path d="M5 7V5a3 3 0 0 1 5-2" />
    </svg>
  );
}
