import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { SdkMatch } from "@/lib/types";

interface TrackerTableProps {
  sdks: SdkMatch[];
}

function riskVariant(level?: string): "destructive" | "warning" | "success" | "secondary" {
  switch (level) {
    case "high":
      return "destructive";
    case "medium":
      return "warning";
    case "low":
      return "success";
    default:
      return "secondary";
  }
}

export function TrackerTable({ sdks }: TrackerTableProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Third-party trackers</CardTitle>
      </CardHeader>
      <CardContent>
        {sdks.length === 0 ? (
          <p className="text-sm text-zinc-500">
            No known trackers detected in declared SDK list.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-zinc-200 text-left text-zinc-500 dark:border-zinc-800">
                  <th className="pb-3 pr-4 font-medium">SDK</th>
                  <th className="pb-3 pr-4 font-medium">Category</th>
                  <th className="pb-3 pr-4 font-medium">Shared with</th>
                  <th className="pb-3 font-medium">Risk</th>
                </tr>
              </thead>
              <tbody>
                {sdks.map((sdk, i) => (
                  <tr key={`${sdk.sdkName}-${i}`} className="border-b border-zinc-100 last:border-0 dark:border-zinc-800/50">
                    <td className="py-3 pr-4 font-medium">{sdk.sdkName ?? "Unknown"}</td>
                    <td className="py-3 pr-4 capitalize text-zinc-600 dark:text-zinc-400">
                      {sdk.trackerCategory ?? "—"}
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs text-zinc-600 dark:text-zinc-400">
                      {sdk.dataSharedWith ?? "—"}
                    </td>
                    <td className="py-3">
                      <Badge variant={riskVariant(sdk.riskLevel)}>
                        {(sdk.riskLevel ?? "unknown").toUpperCase()}
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
