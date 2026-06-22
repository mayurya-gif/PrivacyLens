const DEVICE_TOKEN_KEY = "privacylens.deviceToken";
const WATCHLIST_KEY = "privacylens.watchlist";
const ALERTS_KEY = "privacylens.gradeAlerts";
const DEBUG_PREMIUM_KEY = "privacylens.debugPremium";

export interface WatchlistItem {
  bundleId: string;
  appName: string;
  developerName?: string;
  iconUrl?: string;
  lastKnownGrade?: string;
  addedAt: string;
}

export interface GradeAlert {
  id: string;
  bundleId: string;
  appName: string;
  previousGrade: string;
  newGrade: string;
  detectedAt: string;
}

function readJSON<T>(key: string, fallback: T): T {
  if (typeof window === "undefined") return fallback;
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

function writeJSON(key: string, value: unknown) {
  localStorage.setItem(key, JSON.stringify(value));
}

export function getDeviceToken(): string {
  if (typeof window === "undefined") return "";
  let token = localStorage.getItem(DEVICE_TOKEN_KEY);
  if (!token) {
    token =
      typeof crypto !== "undefined" && crypto.randomUUID
        ? `web-${crypto.randomUUID()}`
        : `web-${Date.now()}`;
    localStorage.setItem(DEVICE_TOKEN_KEY, token);
  }
  return token;
}

export function getWatchlist(): WatchlistItem[] {
  return readJSON<WatchlistItem[]>(WATCHLIST_KEY, []);
}

export function saveWatchlist(items: WatchlistItem[]) {
  writeJSON(WATCHLIST_KEY, items);
}

export function addToWatchlist(item: Omit<WatchlistItem, "addedAt">) {
  const list = getWatchlist();
  if (list.some((w) => w.bundleId === item.bundleId)) return list;
  const next = [{ ...item, addedAt: new Date().toISOString() }, ...list];
  saveWatchlist(next);
  return next;
}

export function removeFromWatchlist(bundleId: string) {
  const next = getWatchlist().filter((w) => w.bundleId !== bundleId);
  saveWatchlist(next);
  return next;
}

export function getGradeAlerts(): GradeAlert[] {
  return readJSON<GradeAlert[]>(ALERTS_KEY, []);
}

export function addGradeAlert(alert: Omit<GradeAlert, "id" | "detectedAt">) {
  const alerts = getGradeAlerts();
  const entry: GradeAlert = {
    ...alert,
    id: `${alert.bundleId}-${Date.now()}`,
    detectedAt: new Date().toISOString(),
  };
  writeJSON(ALERTS_KEY, [entry, ...alerts].slice(0, 50));
}

export function isDebugPremium(): boolean {
  if (typeof window === "undefined") return false;
  return localStorage.getItem(DEBUG_PREMIUM_KEY) === "true";
}

export function setDebugPremium(enabled: boolean) {
  localStorage.setItem(DEBUG_PREMIUM_KEY, enabled ? "true" : "false");
}
