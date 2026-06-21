"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { getAppProfile, getAnalysisStatus } from "@/lib/api";
import {
  ANALYSIS_POLL_INTERVAL_MS,
  ANALYSIS_POLL_MAX_ATTEMPTS,
  isAnalysisComplete,
  isAnalysisFailed,
  waitForAnalysisPoll,
} from "@/lib/polling";
import type { AppProfile } from "@/lib/types";

interface AnalysisPendingProps {
  bundleId: string;
  initialProfile: AppProfile;
}

export function AnalysisPending({ bundleId, initialProfile }: AnalysisPendingProps) {
  const router = useRouter();
  const [message, setMessage] = useState("Analyzing privacy policy…");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function poll() {
      for (let i = 0; i < ANALYSIS_POLL_MAX_ATTEMPTS; i++) {
        if (cancelled) return;

        try {
          const status = await getAnalysisStatus(bundleId);
          if (status.status === "started") {
            setMessage("Running policy analysis…");
          }
          if (isAnalysisFailed(status.status)) {
            setError(status.error ?? "Analysis failed. Please try again.");
            return;
          }

          const profile = await getAppProfile(bundleId);
          if (isAnalysisComplete(profile)) {
            router.refresh();
            return;
          }
        } catch {
          if (!cancelled) {
            setError("Could not reach the analysis service.");
          }
          return;
        }

        await waitForAnalysisPoll(ANALYSIS_POLL_INTERVAL_MS);
      }

      if (!cancelled) {
        setError("Analysis is taking longer than expected. Please refresh shortly.");
      }
    }

    poll();
    return () => {
      cancelled = true;
    };
  }, [bundleId, router]);

  return (
    <div className="rounded-2xl bg-zinc-50 p-8 text-center dark:bg-zinc-900/50">
      {error ? (
        <p className="text-sm text-red-500">{error}</p>
      ) : (
        <>
          <Loader2 className="mx-auto mb-4 h-8 w-8 animate-spin text-zinc-400" />
          <p className="font-medium">{initialProfile.appName}</p>
          <p className="mt-2 text-sm text-zinc-600 dark:text-zinc-400">{message}</p>
          <p className="mt-4 text-xs text-zinc-500">
            Based on publicly declared information. Actual data practices may differ.
          </p>
        </>
      )}
    </div>
  );
}
