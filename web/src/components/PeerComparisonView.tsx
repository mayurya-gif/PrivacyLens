import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { PeerComparison } from "@/lib/types";

function percentileColor(percentile: number) {
  if (percentile >= 0.8) return "#34C759";
  if (percentile >= 0.6) return "#30D158";
  if (percentile >= 0.4) return "#FF9500";
  if (percentile >= 0.2) return "#FF6B00";
  return "#FF3B30";
}

export function PeerComparisonView({ peer }: { peer: PeerComparison }) {
  const color = percentileColor(peer.percentile);

  return (
    <Card>
      <CardHeader>
        <CardTitle>How it compares</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <p className="text-sm leading-relaxed text-zinc-700 dark:text-zinc-300">{peer.verdict}</p>

        <div className="space-y-2">
          <div className="h-2 overflow-hidden rounded-full bg-zinc-200 dark:bg-zinc-800">
            <div
              className="h-full rounded-full transition-all duration-700"
              style={{
                width: `${Math.round(peer.percentile * 100)}%`,
                backgroundColor: color,
              }}
            />
          </div>
          <div className="flex items-center justify-between text-[10px] text-zinc-500">
            <span>Worst</span>
            <span className="text-xs font-medium text-zinc-600 dark:text-zinc-400">
              #{peer.rank} of {peer.total} {peer.category} apps
            </span>
            <span>Best</span>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
