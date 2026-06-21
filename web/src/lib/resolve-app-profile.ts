import { analyzeApp, ApiError, getAppProfile } from "./api";
import { lookupItunesApp } from "./itunes";
import type { AppProfile } from "./types";

/**
 * Load an app profile for the detail page.
 * 1. Backend cache → 2. Trigger analysis → 3. iTunes metadata fallback
 */
export async function resolveAppProfile(bundleId: string): Promise<AppProfile | null> {
  try {
    const profile = await getAppProfile(bundleId);

    if (profile.riskScore || profile.analysisStatus === "complete") {
      return profile;
    }

    try {
      return await analyzeApp(bundleId);
    } catch {
      return profile;
    }
  } catch (error) {
    const isNotFound = error instanceof ApiError && error.status === 404;

    if (isNotFound) {
      try {
        return await analyzeApp(bundleId);
      } catch {
        // Fall through to iTunes lookup
      }
    }

    return lookupItunesApp(bundleId);
  }
}
