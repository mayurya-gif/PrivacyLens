"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Loader2 } from "lucide-react";
import { GradeRing } from "@/components/GradeRing";
import { SearchBar } from "@/components/SearchBar";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { getClientApiUrl } from "@/lib/api";
import type { AppProfile, SearchResult } from "@/lib/types";
import { gradeColor, verdictText } from "@/lib/utils";

function CompareContent() {
  const searchParams = useSearchParams();
  const [appA, setAppA] = useState<AppProfile | null>(null);
  const [appB, setAppB] = useState<AppProfile | null>(null);
  const [loadingA, setLoadingA] = useState(false);
  const [loadingB, setLoadingB] = useState(false);

  const fetchProfile = useCallback(async (bundleId: string): Promise<AppProfile> => {
    const base = getClientApiUrl();
    let res = await fetch(`${base}/apps/${encodeURIComponent(bundleId)}`);
    if (res.ok) {
      const profile = (await res.json()) as AppProfile;
      if (profile.riskScore) return profile;
    }
    res = await fetch(`${base}/apps/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ bundleId }),
    });
    if (!res.ok) throw new Error("Failed to load app");
    return res.json() as Promise<AppProfile>;
  }, []);

  const loadApp = useCallback(
    async (bundleId: string, slot: "a" | "b") => {
      const setLoading = slot === "a" ? setLoadingA : setLoadingB;
      const setApp = slot === "a" ? setAppA : setAppB;
      setLoading(true);
      try {
        const profile = await fetchProfile(bundleId);
        setApp(profile);
      } catch {
        setApp(null);
      } finally {
        setLoading(false);
      }
    },
    [fetchProfile]
  );

  useEffect(() => {
    const a = searchParams.get("a");
    const b = searchParams.get("b");
    if (a) loadApp(a, "a");
    if (b) loadApp(b, "b");
  }, [searchParams, loadApp]);

  function handleSelect(slot: "a" | "b") {
    return (result: SearchResult) => loadApp(result.bundleId, slot);
  }

  return (
    <main className="mx-auto max-w-5xl px-4 py-12">
      <div className="mb-10 text-center">
        <h1 className="text-3xl font-bold tracking-tight">Compare apps</h1>
        <p className="mt-2 text-zinc-600 dark:text-zinc-400">
          Side-by-side privacy grade comparison
        </p>
      </div>

      <div className="mb-8 grid gap-4 sm:grid-cols-2">
        <div>
          <label className="mb-2 block text-sm font-medium text-zinc-500">App A</label>
          <SearchBar autoNavigate={false} onSelect={handleSelect("a")} />
        </div>
        <div>
          <label className="mb-2 block text-sm font-medium text-zinc-500">App B</label>
          <SearchBar autoNavigate={false} onSelect={handleSelect("b")} />
        </div>
      </div>

      <div className="grid gap-6 sm:grid-cols-2">
        <ComparePanel app={appA} loading={loadingA} label="App A" />
        <ComparePanel app={appB} loading={loadingB} label="App B" />
      </div>

      {appA?.riskScore && appB?.riskScore && (
        <Card className="mt-8">
          <CardHeader>
            <CardTitle>Verdict</CardTitle>
          </CardHeader>
          <CardContent>
            <ComparisonVerdict appA={appA} appB={appB} />
          </CardContent>
        </Card>
      )}

      <p className="mt-8 text-center text-xs text-zinc-500">
        Based on publicly declared information. Actual data practices may differ.
      </p>
    </main>
  );
}

function ComparePanel({
  app,
  loading,
  label,
}: {
  app: AppProfile | null;
  loading: boolean;
  label: string;
}) {
  if (loading) {
    return (
      <Card className="flex h-64 items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-zinc-400" />
      </Card>
    );
  }

  if (!app) {
    return (
      <Card className="flex h-64 items-center justify-center">
        <p className="text-sm text-zinc-500">Search for {label}</p>
      </Card>
    );
  }

  const score = app.riskScore;

  return (
    <Card>
      <CardContent className="p-6">
        <div className="flex items-center gap-4">
          {app.iconUrl && (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={app.iconUrl} alt="" className="h-14 w-14 rounded-xl" />
          )}
          <div>
            <h2 className="font-semibold">{app.appName}</h2>
            <p className="text-sm text-zinc-500">{app.developerName}</p>
          </div>
        </div>

        {score ? (
          <>
            <div className="my-6 flex justify-center">
              <GradeRing score={score} size={140} />
            </div>
            <p className="text-center text-sm text-zinc-600 dark:text-zinc-400">
              {verdictText(score.overallGrade)}
            </p>
            <Separator className="my-4" />
            <div className="space-y-2 text-sm">
              <CompareRow label="Data collected" value={score.collectionScore} />
              <CompareRow label="Sharing" value={score.sharingScore} />
              <CompareRow label="Transparency" value={score.consistencyScore} />
              <CompareRow
                label="High-risk trackers"
                valueText={String(score.highRiskSdks)}
                isText
              />
              <CompareRow
                label="Sells data"
                valueText={score.sellsData ? "Yes" : "No"}
                isText
                isRisk={score.sellsData}
              />
            </div>
          </>
        ) : (
          <p className="mt-6 text-center text-sm text-zinc-500">Not yet analyzed</p>
        )}
      </CardContent>
    </Card>
  );
}

function CompareRow({
  label,
  value,
  valueText,
  isText,
  isRisk,
}: {
  label: string;
  value?: number;
  valueText?: string;
  isText?: boolean;
  isRisk?: boolean;
}) {
  return (
    <div className="flex items-center justify-between">
      <span className="text-zinc-500">{label}</span>
      {isText ? (
        <span className={isRisk ? "font-medium text-red-500" : ""}>{valueText}</span>
      ) : (
        <span className="font-mono text-sm">{Math.round((value ?? 0) * 100)}%</span>
      )}
    </div>
  );
}

function ComparisonVerdict({ appA, appB }: { appA: AppProfile; appB: AppProfile }) {
  const scoreA = appA.riskScore!.overallScore;
  const scoreB = appB.riskScore!.overallScore;
  const winner = scoreA >= scoreB ? appA : appB;
  const loser = scoreA >= scoreB ? appB : appA;
  const diff = Math.abs(scoreA - scoreB);

  if (diff < 0.05) {
    return (
      <p>
        <strong>{appA.appName}</strong> and <strong>{appB.appName}</strong> have
        similar privacy grades. Review the arc breakdowns for specific differences.
      </p>
    );
  }

  return (
    <p>
      <strong style={{ color: gradeColor(winner.riskScore!.overallGrade) }}>
        {winner.appName}
      </strong>{" "}
      has a better privacy grade ({winner.riskScore!.overallGrade}) than{" "}
      <strong>{loser.appName}</strong> ({loser.riskScore!.overallGrade}).
    </p>
  );
}

export default function ComparePage() {
  return (
    <Suspense
      fallback={
        <main className="flex flex-1 items-center justify-center">
          <Loader2 className="h-8 w-8 animate-spin text-zinc-400" />
        </main>
      }
    >
      <CompareContent />
    </Suspense>
  );
}
