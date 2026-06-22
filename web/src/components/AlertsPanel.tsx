"use client";

import { useEffect, useState } from "react";
import { Bell, BellOff } from "lucide-react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { getGradeAlerts, isDebugPremium, setDebugPremium } from "@/lib/client-storage";
import type { GradeAlert } from "@/lib/client-storage";
import { gradeColor } from "@/lib/utils";

function formatDate(iso: string) {
  return new Date(iso).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

export function AlertsPanel() {
  const [isPremium, setIsPremium] = useState(false);
  const [alerts, setAlerts] = useState<GradeAlert[]>([]);

  useEffect(() => {
    setIsPremium(isDebugPremium());
    setAlerts(getGradeAlerts());
  }, []);

  if (!isPremium) {
    return (
      <div className="space-y-4">
        <header>
          <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">Alerts</h1>
          <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
            Grade-change notifications for watched apps
          </p>
        </header>
        <div className="rounded-2xl bg-zinc-50 py-16 text-center dark:bg-zinc-900/50">
          <Bell className="mx-auto h-14 w-14 text-zinc-300" />
          <p className="mt-4 text-lg font-semibold">Pro feature</p>
          <p className="mx-auto mt-2 max-w-sm text-sm text-zinc-500">
            Upgrade to get notified when a watched app&apos;s privacy grade changes.
          </p>
          <Button
            className="mt-6"
            onClick={() => {
              setDebugPremium(true);
              setIsPremium(true);
            }}
          >
            Enable debug Pro (testing)
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <header>
        <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">Alerts</h1>
        <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
          Privacy grade changes on your watchlist
        </p>
      </header>

      {alerts.length === 0 ? (
        <div className="rounded-2xl bg-zinc-50 py-16 text-center dark:bg-zinc-900/50">
          <BellOff className="mx-auto h-14 w-14 text-zinc-300" />
          <p className="mt-4 font-medium">No alerts yet</p>
          <p className="mt-2 text-sm text-zinc-500">
            We&apos;ll list grade changes here when a watched app&apos;s score updates.
          </p>
          <Button variant="outline" className="mt-6" asChild>
            <Link href="/">Go to watchlist</Link>
          </Button>
        </div>
      ) : (
        <ul className="space-y-3">
          {alerts.map((alert) => (
            <li key={alert.id}>
              <Card>
                <CardContent className="p-4">
                  <Link
                    href={`/app/${encodeURIComponent(alert.bundleId)}`}
                    className="font-medium hover:underline"
                  >
                    {alert.appName}
                  </Link>
                  <div className="mt-2 flex items-center gap-2">
                    <span
                      className="font-mono font-semibold"
                      style={{ color: gradeColor(alert.previousGrade) }}
                    >
                      {alert.previousGrade}
                    </span>
                    <span className="text-zinc-400">→</span>
                    <span
                      className="font-mono font-bold"
                      style={{ color: gradeColor(alert.newGrade) }}
                    >
                      {alert.newGrade}
                    </span>
                  </div>
                  <p className="mt-2 text-xs text-zinc-500">{formatDate(alert.detectedAt)}</p>
                </CardContent>
              </Card>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
