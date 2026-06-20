import type { AppProfile, SearchResult } from "./types";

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

export async function analyzeApp(bundleId: string): Promise<AppProfile> {
  return fetchJSON<AppProfile>("/apps/analyze", {
    method: "POST",
    body: JSON.stringify({ bundleId }),
    cache: "no-store",
  });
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
