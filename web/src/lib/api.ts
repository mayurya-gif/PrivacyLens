import type {
  AnalyzedAppsList,
  AppProfile,
  BreachRegisterResponse,
  BreachResult,
  HealthScore,
  PeerComparison,
  PolicyChange,
  RemovalStatus,
  RightsRequestType,
  RightsTemplate,
  RiskScore,
  SearchResult,
  SignalGroup,
} from "./types";
import {
  ANALYSIS_POLL_INTERVAL_MS,
  ANALYSIS_POLL_MAX_ATTEMPTS,
  isAnalysisComplete,
  isAnalysisFailed,
  waitForAnalysisPoll,
} from "./polling";

function getBaseUrl(): string {
  if (typeof window === "undefined") {
    return process.env.API_URL ?? "http://127.0.0.1:8000";
  }
  return process.env.NEXT_PUBLIC_API_URL ?? "/api";
}

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status?: number
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function fetchJSON<T>(path: string, init?: RequestInit): Promise<T> {
  const isServer = typeof window === "undefined";

  try {
    const res = await fetch(`${getBaseUrl()}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...init?.headers,
      },
      ...(isServer && init?.cache !== "no-store" ? { next: { revalidate: 300 } } : {}),
    });

    const bodyText = await res.text();

    if (!res.ok) {
      let message = `API error ${res.status}: ${path}`;
      try {
        const body = JSON.parse(bodyText) as { message?: string };
        if (body.message) message = body.message;
      } catch {
        // ignore non-json bodies
      }
      throw new ApiError(message, res.status);
    }

    return JSON.parse(bodyText) as T;
  } catch (error) {
    if (error instanceof ApiError) {
      throw error;
    }
    throw new ApiError(
      "PrivacyLens backend is not running. From the repo root run: npm run dev (or npm run dev:api in a separate terminal)"
    );
  }
}

export async function getAppProfile(bundleId: string): Promise<AppProfile> {
  return fetchJSON<AppProfile>(`/apps/${encodeURIComponent(bundleId)}`, {
    cache: "no-store",
  });
}

export async function listAnalyzedApps(
  limit = 50,
  offset = 0
): Promise<AnalyzedAppsList> {
  return fetchJSON<AnalyzedAppsList>(
    `/apps?limit=${limit}&offset=${offset}`,
    { cache: "no-store" }
  );
}

export async function reanalyzeApp(bundleId: string, sync = false): Promise<AppProfile> {
  const query = sync ? "?sync=true" : "";
  return fetchJSON<AppProfile>(
    `/apps/${encodeURIComponent(bundleId)}/reanalyze${query}`,
    {
      method: "POST",
      cache: "no-store",
    }
  );
}

export async function analyzeApp(bundleId: string, sync = false): Promise<AppProfile> {
  const query = sync ? "?sync=true" : "";
  return fetchJSON<AppProfile>(`/apps/analyze${query}`, {
    method: "POST",
    body: JSON.stringify({ bundleId }),
    cache: "no-store",
  });
}

export async function getAnalysisStatus(bundleId: string): Promise<{
  bundleId: string;
  jobId?: string;
  status: string;
  error?: string;
}> {
  return fetchJSON(`/apps/${encodeURIComponent(bundleId)}/status`, {
    cache: "no-store",
  });
}

export async function pollUntilComplete(
  bundleId: string,
  maxAttempts = ANALYSIS_POLL_MAX_ATTEMPTS,
  intervalMs = ANALYSIS_POLL_INTERVAL_MS
): Promise<AppProfile> {
  for (let i = 0; i < maxAttempts; i++) {
    const profile = await getAppProfile(bundleId);
    if (isAnalysisComplete(profile)) {
      return profile;
    }
    if (isAnalysisFailed(profile.analysisStatus)) {
      throw new ApiError("Analysis failed");
    }
    await waitForAnalysisPoll(intervalMs);
  }
  throw new ApiError("Analysis timed out");
}

export async function getScoreHistory(bundleId: string): Promise<RiskScore[]> {
  return fetchJSON<RiskScore[]>(
    `/apps/${encodeURIComponent(bundleId)}/scores/history`,
    { cache: "no-store" }
  );
}

export async function getAppSignals(bundleId: string): Promise<SignalGroup> {
  return fetchJSON<SignalGroup>(`/apps/${encodeURIComponent(bundleId)}/signals`, {
    cache: "no-store",
  });
}

export async function getPolicyChanges(bundleId: string): Promise<PolicyChange[]> {
  return fetchJSON<PolicyChange[]>(`/apps/${encodeURIComponent(bundleId)}/changes`, {
    cache: "no-store",
  });
}

export async function getPeerComparison(bundleId: string): Promise<PeerComparison | null> {
  try {
    return await fetchJSON<PeerComparison>(
      `/apps/${encodeURIComponent(bundleId)}/peers`,
      { cache: "no-store" }
    );
  } catch {
    return null;
  }
}

export async function searchApps(query: string): Promise<SearchResult[]> {
  return fetchJSON<SearchResult[]>(
    `/search?q=${encodeURIComponent(query)}`,
    { cache: "no-store" }
  );
}

export async function registerDevice(token: string): Promise<void> {
  await fetchJSON("/devices/register", {
    method: "POST",
    body: JSON.stringify({ token }),
    cache: "no-store",
  });
}

export async function getHealthScore(bundleIds: string[]): Promise<HealthScore | null> {
  if (bundleIds.length === 0) return null;
  const result = await fetchJSON<HealthScore | { error: string }>("/health-score", {
    method: "POST",
    body: JSON.stringify(bundleIds),
    cache: "no-store",
  });
  if ("error" in result) return null;
  return result;
}

export async function registerEmailForBreaches(
  email: string,
  deviceToken: string
): Promise<BreachRegisterResponse> {
  return fetchJSON("/breaches/register-email", {
    method: "POST",
    body: JSON.stringify({ email, deviceToken }),
    cache: "no-store",
  });
}

export async function getBreachResults(deviceToken: string): Promise<BreachResult[]> {
  return fetchJSON(
    `/breaches/results?deviceToken=${encodeURIComponent(deviceToken)}`,
    { cache: "no-store" }
  );
}

export async function getRightsRequestTypes(): Promise<RightsRequestType[]> {
  return fetchJSON("/rights/types", { cache: "no-store" });
}

export async function generateRightsRequest(body: {
  bundleId: string;
  requestType: string;
  userName: string;
  userEmail: string;
}): Promise<RightsTemplate> {
  return fetchJSON("/rights/generate", {
    method: "POST",
    body: JSON.stringify(body),
    cache: "no-store",
  });
}

export async function startDataRemoval(body: {
  deviceToken: string;
  firstName: string;
  lastName: string;
  city: string;
  state: string;
  birthYear: number;
}): Promise<RemovalStatus> {
  return fetchJSON("/apps/removal/start", {
    method: "POST",
    body: JSON.stringify(body),
    cache: "no-store",
  });
}

export async function getRemovalStatus(deviceToken: string): Promise<RemovalStatus> {
  return fetchJSON(
    `/apps/removal/status?deviceToken=${encodeURIComponent(deviceToken)}`,
    { cache: "no-store" }
  );
}

/** @deprecated Use relative `/api` via searchApps() — kept for legacy call sites */
export function getClientApiUrl(): string {
  return getBaseUrl();
}
