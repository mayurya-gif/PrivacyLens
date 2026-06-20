import type { AppProfile, RiskScore, SearchResult } from "./types";

const API_URL = process.env.API_URL ?? "http://localhost:8000";

async function fetchJSON<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
    next: init?.cache === "no-store" ? undefined : { revalidate: 300 },
  });

  if (!res.ok) {
    throw new Error(`API error ${res.status}: ${path}`);
  }

  return res.json() as Promise<T>;
}

export async function getAppProfile(bundleId: string): Promise<AppProfile> {
  return fetchJSON<AppProfile>(`/apps/${encodeURIComponent(bundleId)}`, {
    cache: "no-store",
  });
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
  maxAttempts = 30,
  intervalMs = 2000
): Promise<AppProfile> {
  for (let i = 0; i < maxAttempts; i++) {
    const profile = await getAppProfile(bundleId);
    if (profile.analysisStatus === "complete") {
      return profile;
    }
    if (profile.analysisStatus === "failed") {
      throw new Error("Analysis failed");
    }
    await new Promise((resolve) => setTimeout(resolve, intervalMs));
  }
  throw new Error("Analysis timed out");
}

export async function getScoreHistory(bundleId: string): Promise<RiskScore[]> {
  return fetchJSON<RiskScore[]>(
    `/apps/${encodeURIComponent(bundleId)}/scores/history`,
    { cache: "no-store" }
  );
}

export async function searchApps(query: string): Promise<SearchResult[]> {
  return fetchJSON<SearchResult[]>(
    `/search?q=${encodeURIComponent(query)}`,
    { cache: "no-store" }
  );
}

export function getClientApiUrl(): string {
  return process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
}
