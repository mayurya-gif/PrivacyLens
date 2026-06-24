"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Loader2, Plus, Shield, Trash2 } from "lucide-react";
import { HealthScoreCard } from "@/components/HealthScoreCard";
import { SearchBar } from "@/components/SearchBar";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { getAppProfile, getHealthScore, registerDevice } from "@/lib/api";
import {
  addGradeAlert,
  addToWatchlist,
  getDeviceToken,
  getWatchlist,
  isDebugPremium,
  removeFromWatchlist,
  saveWatchlist,
  type WatchlistItem,
} from "@/lib/client-storage";
import type { AppProfile, HealthScore, SearchResult } from "@/lib/types";
import { gradeColor } from "@/lib/utils";

const FREE_WATCHLIST = 5;

export function WatchlistPanel() {
  const [watchlist, setWatchlist] = useState<WatchlistItem[]>([]);
  const [profiles, setProfiles] = useState<Record<string, AppProfile>>({});
  const [health, setHealth] = useState<HealthScore | null>(null);
  const [loading, setLoading] = useState(true);
  const [isPremium, setIsPremium] = useState(false);
  const [showAdd, setShowAdd] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setIsPremium(isDebugPremium());
    const items = getWatchlist();
    setWatchlist(items);

    const token = getDeviceToken();
    try {
      await registerDevice(token);
    } catch {
      // device registration optional for watchlist
    }

    const loaded: Record<string, AppProfile> = {};
    for (const item of items) {
      try {
        const profile = await getAppProfile(item.bundleId);
        loaded[item.bundleId] = profile;

        const grade = profile.riskScore?.overallGrade;
        if (grade && item.lastKnownGrade && item.lastKnownGrade !== grade && isDebugPremium()) {
          addGradeAlert({
            bundleId: item.bundleId,
            appName: profile.appName,
            previousGrade: item.lastKnownGrade,
            newGrade: grade,
          });
        }
        if (grade) item.lastKnownGrade = grade;
      } catch {
        // keep row with cached metadata
      }
    }
    saveWatchlist(items);
    setProfiles(loaded);

    if (items.length > 0) {
      try {
        setHealth(await getHealthScore(items.map((i) => i.bundleId)));
      } catch {
        setHealth(null);
      }
    } else {
      setHealth(null);
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function handleAdd(result: SearchResult) {
    if (!isPremium && watchlist.length >= FREE_WATCHLIST) {
      alert(`Free plan supports up to ${FREE_WATCHLIST} watched apps. Enable debug premium in Tools for testing.`);
      return;
    }
    addToWatchlist({
      bundleId: result.bundleId,
      appName: result.appName,
      developerName: result.developerName,
      iconUrl: result.iconUrl,
    });
    setShowAdd(false);
    await load();
  }

  function handleRemove(bundleId: string) {
    removeFromWatchlist(bundleId);
    void load();
  }

  const grades = watchlist
    .map((w) => profiles[w.bundleId]?.riskScore?.overallGrade)
    .filter(Boolean) as string[];
  const avgGrade = grades.length
    ? ["A", "B", "C", "D", "F"][
        Math.round(
          grades.reduce(
            (s, g) => s + ({ A: 4, B: 3, C: 2, D: 1, F: 0 }[g] ?? 0),
            0
          ) / grades.length
        )
      ]
    : "—";

  if (loading && watchlist.length === 0) {
    return (
      <div className="flex justify-center py-20">
        <Loader2 className="h-8 w-8 animate-spin text-zinc-400" />
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">
            Know your exposure. Take control.
          </h1>
          <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
            PrivacyLens reads what apps publicly disclose — then shows you what it means and what to do.
          </p>
        </div>
        <Button size="sm" onClick={() => setShowAdd((v) => !v)}>
          <Plus className="mr-1 h-4 w-4" />
          Add
        </Button>
      </div>

      {showAdd && (
        <Card>
          <CardContent className="p-4">
            <SearchBar
              autoNavigate={false}
              onSelect={(r) => void handleAdd(r)}
              placeholder="Search App Store apps to watch…"
            />
          </CardContent>
        </Card>
      )}

      {watchlist.length > 0 && (
        <Card>
          <CardContent className="flex items-center justify-between p-4">
            <div>
              <p className="text-xs text-zinc-500">Your watchlist</p>
              <p className="font-semibold">
                {watchlist.length} app{watchlist.length === 1 ? "" : "s"}
              </p>
            </div>
            <span
              className="text-3xl font-bold"
              style={{ color: gradeColor(avgGrade === "—" ? "C" : avgGrade) }}
            >
              {avgGrade}
            </span>
          </CardContent>
        </Card>
      )}

      {health && (
        <HealthScoreCard
          health={health}
          isBlurred={!isPremium}
          onUpgrade={() =>
            alert("PrivacyLens Pro unlocks your full privacy health score. Use debug premium in Tools for testing.")
          }
        />
      )}

      {watchlist.length === 0 ? (
        <div className="rounded-2xl bg-zinc-50 py-16 text-center dark:bg-zinc-900/50">
          <Shield className="mx-auto h-14 w-14 text-zinc-300" />
          <p className="mt-4 text-lg font-semibold">No apps on your watchlist</p>
          <p className="mt-2 text-sm text-zinc-500">
            Tap Add to search any App Store app and see our privacy assessment.
          </p>
          <Button className="mt-6" onClick={() => setShowAdd(true)}>
            <Plus className="mr-1 h-4 w-4" />
            Add app
          </Button>
        </div>
      ) : (
        <ul className="space-y-3">
          {watchlist.map((item) => {
            const profile = profiles[item.bundleId];
            const grade = profile?.riskScore?.overallGrade ?? "?";
            return (
              <li key={item.bundleId}>
                <Card>
                  <CardContent className="flex items-center gap-3 p-4">
                    <Link
                      href={`/app/${encodeURIComponent(item.bundleId)}`}
                      className="flex min-w-0 flex-1 items-center gap-3"
                    >
                      {item.iconUrl ? (
                        // eslint-disable-next-line @next/next/no-img-element
                        <img src={item.iconUrl} alt="" className="h-14 w-14 rounded-xl" />
                      ) : (
                        <div className="h-14 w-14 rounded-xl bg-zinc-200 dark:bg-zinc-800" />
                      )}
                      <div className="min-w-0">
                        <p className="truncate font-medium">{item.appName}</p>
                        <p className="truncate text-sm text-zinc-500">{item.developerName}</p>
                        {profile?.riskScore?.sellsData && (
                          <span className="mt-1 inline-block rounded-full bg-[#FF3B30] px-2 py-0.5 text-[10px] font-medium text-white">
                            Sells your data
                          </span>
                        )}
                      </div>
                    </Link>
                    <div
                      className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full text-lg font-bold text-white"
                      style={{ backgroundColor: gradeColor(grade) }}
                    >
                      {grade}
                    </div>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="shrink-0 text-zinc-400"
                      onClick={() => handleRemove(item.bundleId)}
                      aria-label="Remove from watchlist"
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </CardContent>
                </Card>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
