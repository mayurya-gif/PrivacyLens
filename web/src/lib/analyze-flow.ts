import type { AppProfile } from "./types";
import {
  analyzeApp,
  getAppProfile,
  pollUntilComplete,
  reanalyzeApp,
} from "./api";
import {
  ANALYSIS_POLL_INTERVAL_MS,
  ANALYSIS_POLL_MAX_ATTEMPTS,
  isAnalysisComplete,
  isAnalysisFailed,
  waitForAnalysisPoll,
} from "./polling";

export async function runAnalysisFlow(
  bundleId: string,
  options?: { reanalyze?: boolean }
): Promise<AppProfile> {
  const initial = options?.reanalyze
    ? await reanalyzeApp(bundleId)
    : await analyzeApp(bundleId);

  if (isAnalysisComplete(initial)) {
    return initial;
  }

  for (let i = 0; i < ANALYSIS_POLL_MAX_ATTEMPTS; i++) {
    await waitForAnalysisPoll(ANALYSIS_POLL_INTERVAL_MS);
    const latest = await getAppProfile(bundleId);
    if (isAnalysisComplete(latest)) {
      return latest;
    }
    if (isAnalysisFailed(latest.analysisStatus)) {
      throw new Error("Analysis failed.");
    }
  }

  throw new Error("Analysis is taking longer than expected. Please refresh.");
}

/** Poll until complete — used when analyze already started. */
export { pollUntilComplete };
