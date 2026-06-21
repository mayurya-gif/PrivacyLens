"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Loader2 } from "lucide-react";
import { AnalyzeActionButton } from "@/components/AnalyzeActionButton";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { listAnalyzedApps } from "@/lib/api";
import type { AnalyzedAppSummary } from "@/lib/types";
import { gradeColor } from "@/lib/utils";

function formatAnalyzedAt(iso?: string) {
  if (!iso) return "Unknown";
  return new Date(iso).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

function AppHistoryRow({
  app,
  onReanalyzed,
}: {
  app: AnalyzedAppSummary;
  onReanalyzed: () => void;
}) {
  const grade = app.overallGrade ?? "?";
  const isPending =
    app.analysisStatus === "pending" ||
    app.analysisStatus === "processing" ||
    app.analysisStatus === "queued";

  return (
    <Card className="overflow-hidden">
      <CardContent className="flex flex-col gap-4 p-4 sm:flex-row sm:items-center">
        <Link
          href={`/app/${encodeURIComponent(app.bundleId)}`}
          className="flex min-w-0 flex-1 items-center gap-3 hover:opacity-80"
        >
          {app.iconUrl ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={app.iconUrl} alt="" className="h-12 w-12 shrink-0 rounded-xl" />
          ) : (
            <div className="h-12 w-12 shrink-0 rounded-xl bg-zinc-200 dark:bg-zinc-800" />
          )}
          <div className="min-w-0">
            <p className="truncate font-medium">{app.appName}</p>
            <p className="truncate text-sm text-zinc-500">{app.developerName}</p>
            <p className="mt-1 text-xs text-zinc-400">
              Analyzed {formatAnalyzedAt(app.lastAnalyzedAt)}
            </p>
          </div>
        </Link>

        <div className="flex items-center justify-between gap-3 sm:flex-col sm:items-end">
          <div
            className="flex h-10 w-10 items-center justify-center rounded-full text-lg font-bold text-white"
            style={{ backgroundColor: gradeColor(grade) }}
          >
            {grade}
          </div>
          <div className="flex items-center gap-2">
            {isPending && <Badge variant="secondary">Updating…</Badge>}
            <AnalyzeActionButton
              bundleId={app.bundleId}
              reanalyze
              size="sm"
              variant="outline"
              onComplete={onReanalyzed}
            />
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

export function AnalyzedAppsHistory() {
  const [apps, setApps] = useState<AnalyzedAppSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await listAnalyzedApps(100, 0);
      setApps(data.apps);
      setTotal(data.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load history.");
      setApps([]);
      setTotal(0);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) {
    return (
      <div className="flex justify-center py-16">
        <Loader2 className="h-8 w-8 animate-spin text-zinc-400" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-2xl bg-red-50 p-6 text-center text-sm text-red-600 dark:bg-red-950/30 dark:text-red-400">
        {error}
      </div>
    );
  }

  if (apps.length === 0) {
    return (
      <div className="rounded-2xl bg-zinc-50 p-10 text-center dark:bg-zinc-900/50">
        <p className="text-zinc-600 dark:text-zinc-400">No apps analyzed yet.</p>
        <p className="mt-2 text-sm text-zinc-500">
          Search for an app on the home page to run your first analysis.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <p className="text-sm text-zinc-500">
        {total} app{total === 1 ? "" : "s"} analyzed — sorted by most recent
      </p>
      {apps.map((app) => (
        <AppHistoryRow key={app.bundleId} app={app} onReanalyzed={load} />
      ))}
    </div>
  );
}
