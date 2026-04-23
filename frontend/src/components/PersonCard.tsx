import type { Person } from "@/api/types";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

function initials(p: Person): string {
  const src = p.display_name || p.canonical_email || "?";
  return src
    .replace(/@.*/, "")
    .split(/[\s._-]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((s) => s[0]!.toUpperCase())
    .join("");
}

export function PersonCard({ person }: { person: Person }): JSX.Element {
  const display = person.display_name || person.canonical_email;
  const subtitle = [person.role, person.org].filter(Boolean).join(" · ");

  return (
    <Card>
      <CardHeader>
        <div className="flex items-start gap-3">
          <Avatar className="size-10">
            <AvatarFallback className="bg-primary/15 text-primary">
              {initials(person)}
            </AvatarFallback>
          </Avatar>
          <div className="min-w-0 flex-1">
            <CardTitle className="truncate text-base">{display}</CardTitle>
            <CardDescription className="truncate font-mono text-[0.75rem]">
              {person.canonical_email}
            </CardDescription>
            {subtitle ? (
              <p className="mt-1 text-sm text-foreground/80">{subtitle}</p>
            ) : null}
          </div>
          <Badge variant="outline" className="font-mono text-[0.6875rem]">
            imp {person.importance}
          </Badge>
        </div>
      </CardHeader>
      {person.notes ? (
        <CardContent>
          <p className="whitespace-pre-wrap text-sm text-foreground/80">{person.notes}</p>
        </CardContent>
      ) : null}
    </Card>
  );
}
