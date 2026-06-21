import type { AppProfile, SearchResult } from "./types";

const ITUNES_SEARCH = "https://itunes.apple.com/search";
const ITUNES_LOOKUP = "https://itunes.apple.com/lookup";

export async function searchItunesApps(
  query: string,
  limit = 20
): Promise<SearchResult[]> {
  const url = new URL(ITUNES_SEARCH);
  url.searchParams.set("term", query);
  url.searchParams.set("entity", "software");
  url.searchParams.set("country", "us");
  url.searchParams.set("limit", String(limit));

  const res = await fetch(url.toString(), {
    next: { revalidate: 60 },
  });

  if (!res.ok) {
    throw new Error(`iTunes search failed (${res.status})`);
  }

  const data = (await res.json()) as {
    results?: Array<Record<string, unknown>>;
  };

  return (data.results ?? [])
    .filter((r) => typeof r.bundleId === "string")
    .map((r) => ({
      bundleId: r.bundleId as string,
      appName: (r.trackName as string) ?? "Unknown",
      developerName: r.sellerName as string | undefined,
      iconUrl: r.artworkUrl100 as string | undefined,
      category: r.primaryGenreName as string | undefined,
    }));
}

export async function lookupItunesApp(bundleId: string): Promise<AppProfile | null> {
  const url = new URL(ITUNES_LOOKUP);
  url.searchParams.set("bundleId", bundleId);
  url.searchParams.set("country", "us");
  url.searchParams.set("entity", "software");

  const res = await fetch(url.toString(), {
    next: { revalidate: 3600 },
  });

  if (!res.ok) {
    return null;
  }

  const data = (await res.json()) as {
    resultCount?: number;
    results?: Array<Record<string, unknown>>;
  };

  if (!data.resultCount || !data.results?.[0]) {
    return null;
  }

  const r = data.results[0];
  if (typeof r.bundleId !== "string") {
    return null;
  }

  return {
    bundleId: r.bundleId,
    appName: (r.trackName as string) ?? "Unknown",
    developerName: r.sellerName as string | undefined,
    appStoreUrl: r.trackViewUrl as string | undefined,
    iconUrl: (r.artworkUrl512 as string) ?? (r.artworkUrl100 as string | undefined),
    category: r.primaryGenreName as string | undefined,
    privacyPolicyUrl: r.privacyPolicyUrl as string | undefined,
    sdkMatches: [],
    discrepancies: [],
    dataTypes: [],
    analysisStatus: "not_started",
  };
}
