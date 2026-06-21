export const ANALYSIS_POLL_INTERVAL_MS = 2000;
export const ANALYSIS_POLL_MAX_ATTEMPTS = 120;

export function analysisPollTimeoutMs(): number {
  return ANALYSIS_POLL_INTERVAL_MS * ANALYSIS_POLL_MAX_ATTEMPTS;
}

export async function waitForAnalysisPoll(ms = ANALYSIS_POLL_INTERVAL_MS): Promise<void> {
  await new Promise((resolve) => setTimeout(resolve, ms));
}

export function isAnalysisComplete(profile: {
  analysisStatus?: string;
  riskScore?: unknown;
}): boolean {
  return profile.analysisStatus === "complete" && Boolean(profile.riskScore);
}

export function isAnalysisFailed(status?: string): boolean {
  return status === "failed";
}
