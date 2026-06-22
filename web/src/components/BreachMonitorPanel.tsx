"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { Loader2, MailWarning, Plus, ShieldCheck, ShieldAlert } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  getBreachResults,
  registerDevice,
  registerEmailForBreaches,
} from "@/lib/api";
import { getDeviceToken, isDebugPremium } from "@/lib/client-storage";
import type { BreachResult } from "@/lib/types";

const FREE_EMAIL_LIMIT = 1;

export function BreachMonitorPanel() {
  const [results, setResults] = useState<BreachResult[]>([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [email, setEmail] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isPremium, setIsPremium] = useState(false);

  const registeredEmails = new Set(results.map((r) => r.emailMasked)).size;

  const load = useCallback(async () => {
    setLoading(true);
    setIsPremium(isDebugPremium());
    const token = getDeviceToken();
    try {
      await registerDevice(token);
      setResults(await getBreachResults(token));
    } catch {
      setResults([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!isPremium && registeredEmails >= FREE_EMAIL_LIMIT) {
      alert(`Free plan supports ${FREE_EMAIL_LIMIT} email address. Enable debug Pro in Tools for testing.`);
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const token = getDeviceToken();
      await registerDevice(token);
      await registerEmailForBreaches(email.trim(), token);
      setEmail("");
      setShowForm(false);
      await load();
    } catch {
      setError("Could not check this email address. Please try again.");
    } finally {
      setSubmitting(false);
    }
  }

  const sensitiveCount = results.filter((r) => r.isSensitive).length;

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">Breach monitor</h1>
          <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
            Check if your emails appear in known data breaches
          </p>
        </div>
        <Button size="sm" onClick={() => setShowForm((v) => !v)}>
          <Plus className="mr-1 h-4 w-4" />
          Add
        </Button>
      </div>

      {showForm && (
        <Card>
          <CardContent className="p-4">
            <p className="mb-3 text-xs text-zinc-500">
              Your email is checked securely against known breaches. Only a hash is stored on our
              servers.
            </p>
            <form onSubmit={handleSubmit} className="flex flex-col gap-3 sm:flex-row">
              <Input
                type="email"
                required
                placeholder="Email address"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="flex-1"
              />
              <Button type="submit" disabled={submitting}>
                {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : "Check"}
              </Button>
            </form>
            {error && <p className="mt-2 text-xs text-red-500">{error}</p>}
          </CardContent>
        </Card>
      )}

      {loading ? (
        <div className="flex justify-center py-16">
          <Loader2 className="h-8 w-8 animate-spin text-zinc-400" />
        </div>
      ) : results.length === 0 ? (
        <div className="rounded-2xl bg-zinc-50 py-16 text-center dark:bg-zinc-900/50">
          <MailWarning className="mx-auto h-14 w-14 text-zinc-300" />
          <p className="mt-4 text-lg font-semibold">Monitor your email addresses</p>
          <p className="mx-auto mt-2 max-w-md text-sm text-zinc-500">
            Add your email addresses to check whether they appear in known data breaches.
          </p>
          <Button className="mt-6" onClick={() => setShowForm(true)}>
            Add email address
          </Button>
        </div>
      ) : (
        <>
          <Card>
            <CardContent className="flex items-start gap-3 p-4">
              {sensitiveCount > 0 ? (
                <ShieldAlert className="mt-0.5 h-6 w-6 text-[#FF3B30]" />
              ) : (
                <ShieldCheck className="mt-0.5 h-6 w-6 text-[#34C759]" />
              )}
              <div>
                <p className="font-semibold">
                  {results.length} breach{results.length === 1 ? "" : "es"} found
                </p>
                {sensitiveCount > 0 && (
                  <p className="text-sm text-[#FF3B30]">{sensitiveCount} contain sensitive data</p>
                )}
              </div>
            </CardContent>
          </Card>

          <ul className="space-y-3">
            {results.map((breach) => (
              <li key={`${breach.breachName}-${breach.emailMasked}`}>
                <Card>
                  <CardContent className="p-4">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="font-semibold">{breach.breachName}</p>
                        <p className="text-xs text-zinc-500">{breach.emailMasked}</p>
                      </div>
                      {breach.isSensitive && (
                        <Badge className="bg-[#FF3B30] text-white hover:bg-[#FF3B30]">
                          Sensitive
                        </Badge>
                      )}
                    </div>
                    <p className="mt-2 text-xs text-zinc-500">
                      Breached: {breach.breachDate ?? "Date unknown"}
                    </p>
                    {breach.dataClasses.length > 0 && (
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {breach.dataClasses.map((cls) => (
                          <span
                            key={cls}
                            className="rounded-full bg-zinc-100 px-2 py-0.5 text-[10px] dark:bg-zinc-800"
                          >
                            {cls}
                          </span>
                        ))}
                      </div>
                    )}
                  </CardContent>
                </Card>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}
