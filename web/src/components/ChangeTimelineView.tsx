import { Clock } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { PolicyChange } from "@/lib/types";

function severityColor(severity: string) {
  switch (severity) {
    case "critical":
      return "#FF3B30";
    case "high":
      return "#FF9500";
    default:
      return "#34C759";
  }
}

function formatDate(iso: string) {
  return new Date(iso).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export function ChangeTimelineView({ changes }: { changes: PolicyChange[] }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Privacy history</CardTitle>
      </CardHeader>
      <CardContent>
        {changes.length === 0 ? (
          <div className="flex items-center gap-2 text-sm text-zinc-500">
            <Clock className="h-4 w-4" />
            No changes detected since we started monitoring.
          </div>
        ) : (
          <ul className="space-y-4">
            {changes.map((change) => (
              <li key={change.id} className="flex gap-3">
                <div className="flex flex-col items-center">
                  <span
                    className="mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full"
                    style={{ backgroundColor: severityColor(change.severity) }}
                  />
                  <span className="mt-1 w-px flex-1 bg-zinc-200 dark:bg-zinc-800" />
                </div>
                <div className="pb-2">
                  <p className="text-sm leading-relaxed text-zinc-800 dark:text-zinc-200">
                    {change.description}
                  </p>
                  <p className="mt-1 text-xs text-zinc-500">{formatDate(change.detectedAt)}</p>
                </div>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
