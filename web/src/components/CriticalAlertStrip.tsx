import { AlertTriangle } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import type { ThreatSignal } from "@/lib/types";

interface CriticalAlertStripProps {
  signals: ThreatSignal[];
}

export function CriticalAlertStrip({ signals }: CriticalAlertStripProps) {
  if (signals.length === 0) return null;

  return (
    <div className="mb-6 flex items-start gap-3 rounded-2xl border border-red-200 bg-red-50 p-4 dark:border-red-900/50 dark:bg-red-950/20">
      <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-red-500" />
      <div className="flex flex-wrap gap-2">
        {signals.map((signal) => (
          <Badge
            key={signal.signalKey}
            variant="outline"
            className="border-red-300 bg-red-100 text-red-700 dark:border-red-800 dark:bg-red-950/40 dark:text-red-300"
          >
            {signal.title}
          </Badge>
        ))}
      </div>
    </div>
  );
}
