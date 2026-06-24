"use client";

import { FormEvent, useEffect, useState } from "react";
import { FileText, Loader2, UserMinus } from "lucide-react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  generateRightsRequest,
  getRemovalStatus,
  getRightsRequestTypes,
  registerDevice,
  startDataRemoval,
} from "@/lib/api";
import { getDeviceToken, isDebugPremium, setDebugPremium } from "@/lib/client-storage";
import type { RemovalStatus, RightsRequestType, RightsTemplate } from "@/lib/types";

export function ToolsPanel() {
  const [isPremium, setIsPremium] = useState(false);
  const [rightsTypes, setRightsTypes] = useState<RightsRequestType[]>([]);
  const [removalStatus, setRemovalStatus] = useState<RemovalStatus | null>(null);
  const [activeSection, setActiveSection] = useState<"menu" | "removal" | "rights">("menu");

  useEffect(() => {
    setIsPremium(isDebugPremium());
    void getRightsRequestTypes().then(setRightsTypes).catch(() => setRightsTypes([]));
    const token = getDeviceToken();
    void registerDevice(token)
      .then(() => getRemovalStatus(token))
      .then(setRemovalStatus)
      .catch(() => setRemovalStatus(null));
  }, []);

  if (activeSection === "removal") {
    return (
      <DataRemovalSection
        isPremium={isPremium}
        status={removalStatus}
        onBack={() => setActiveSection("menu")}
        onStatusChange={setRemovalStatus}
        onEnablePremium={() => {
          setDebugPremium(true);
          setIsPremium(true);
        }}
      />
    );
  }

  if (activeSection === "rights") {
    return (
      <RightsSection types={rightsTypes} onBack={() => setActiveSection("menu")} />
    );
  }

  return (
    <div className="space-y-4">
      <header>
        <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">Tools</h1>
        <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
          Take action on your privacy
        </p>
      </header>

      <Card className="cursor-pointer transition hover:shadow-md" onClick={() => setActiveSection("removal")}>
        <CardContent className="flex items-start gap-4 p-4">
          <UserMinus className="h-8 w-8 shrink-0 text-[#007AFF]" />
          <div>
            <p className="font-semibold">Data broker removal</p>
            <p className="mt-1 text-sm text-zinc-500">
              Scan 200+ broker sites and request removal
            </p>
            {!isPremium && (
              <span className="mt-2 inline-block text-xs font-medium text-[#007AFF]">Premium</span>
            )}
          </div>
        </CardContent>
      </Card>

      <Card className="cursor-pointer transition hover:shadow-md" onClick={() => setActiveSection("rights")}>
        <CardContent className="flex items-start gap-4 p-4">
          <FileText className="h-8 w-8 shrink-0 text-[#5856D6]" />
          <div>
            <p className="font-semibold">Privacy rights letters</p>
            <p className="mt-1 text-sm text-zinc-500">
              Pre-filled GDPR &amp; CCPA request templates
            </p>
            <span className="mt-2 inline-block text-xs text-zinc-400">Free</span>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardContent className="p-4">
          <p className="text-sm font-medium">Testing</p>
          <p className="mt-1 text-xs text-zinc-500">
            Toggle Pro features without a subscription (development only).
          </p>
          <div className="mt-3 flex items-center gap-3">
            <Button
              size="sm"
              variant={isPremium ? "default" : "outline"}
              onClick={() => {
                setDebugPremium(true);
                setIsPremium(true);
              }}
            >
              Enable debug Pro
            </Button>
            <Button
              size="sm"
              variant="ghost"
              onClick={() => {
                setDebugPremium(false);
                setIsPremium(false);
              }}
            >
              Disable
            </Button>
          </div>
        </CardContent>
      </Card>

      <p className="text-center text-xs text-zinc-500">
        Also see{" "}
        <Link href="/history" className="text-[#007AFF] hover:underline">
          analysis history
        </Link>{" "}
        and{" "}
        <Link href="/compare" className="text-[#007AFF] hover:underline">
          compare apps
        </Link>
        .
      </p>
    </div>
  );
}

function DataRemovalSection({
  isPremium,
  status,
  onBack,
  onStatusChange,
  onEnablePremium,
}: {
  isPremium: boolean;
  status: RemovalStatus | null;
  onBack: () => void;
  onStatusChange: (s: RemovalStatus) => void;
  onEnablePremium: () => void;
}) {
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({
    firstName: "",
    lastName: "",
    city: "",
    state: "",
    birthYear: "",
  });

  if (!isPremium) {
    return (
      <div className="space-y-4">
        <Button variant="ghost" size="sm" onClick={onBack}>
          ← Tools
        </Button>
        <div className="rounded-2xl bg-zinc-50 py-16 text-center dark:bg-zinc-900/50">
          <UserMinus className="mx-auto h-14 w-14 text-zinc-300" />
          <p className="mt-4 text-lg font-semibold">Data broker removal</p>
          <p className="mx-auto mt-2 max-w-md text-sm text-zinc-500">
            PrivacyLens Pro scans 200+ data broker sites — saving ~21 hours per year vs. manual
            removal.
          </p>
          <Button className="mt-6" onClick={onEnablePremium}>
            Enable debug Pro (testing)
          </Button>
        </div>
      </div>
    );
  }

  const hasScan = status && status.status !== "not_started";

  async function handleStart(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    try {
      const token = getDeviceToken();
      await registerDevice(token);
      const result = await startDataRemoval({
        deviceToken: token,
        firstName: form.firstName,
        lastName: form.lastName,
        city: form.city,
        state: form.state,
        birthYear: parseInt(form.birthYear, 10),
      });
      onStatusChange(result);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-4">
      <Button variant="ghost" size="sm" onClick={onBack}>
        ← Tools
      </Button>
      <h2 className="text-xl font-bold">Data broker removal</h2>

      {hasScan ? (
        <Card>
          <CardContent className="space-y-4 p-6 text-center">
            <p className="text-lg font-semibold capitalize">{status?.status ?? "Scanning"}</p>
            <div className="grid grid-cols-2 gap-4">
              <div className="rounded-xl bg-zinc-50 p-4 dark:bg-zinc-900">
                <p className="text-3xl font-bold">{status?.sitesFound ?? 0}</p>
                <p className="text-xs text-zinc-500">Sites found</p>
              </div>
              <div className="rounded-xl bg-zinc-50 p-4 dark:bg-zinc-900">
                <p className="text-3xl font-bold">{status?.sitesRemoved ?? 0}</p>
                <p className="text-xs text-zinc-500">Removed</p>
              </div>
            </div>
          </CardContent>
        </Card>
      ) : (
        <Card>
          <CardContent className="p-4">
            <p className="mb-4 text-xs text-zinc-500">
              Basic info only — never your SSN. Used to find broker listings.
            </p>
            <form onSubmit={handleStart} className="space-y-3">
              <div className="grid gap-3 sm:grid-cols-2">
                <Input
                  placeholder="First name"
                  required
                  value={form.firstName}
                  onChange={(e) => setForm({ ...form, firstName: e.target.value })}
                />
                <Input
                  placeholder="Last name"
                  required
                  value={form.lastName}
                  onChange={(e) => setForm({ ...form, lastName: e.target.value })}
                />
              </div>
              <Input
                placeholder="City"
                required
                value={form.city}
                onChange={(e) => setForm({ ...form, city: e.target.value })}
              />
              <Input
                placeholder="State (e.g. CA)"
                required
                value={form.state}
                onChange={(e) => setForm({ ...form, state: e.target.value })}
              />
              <Input
                placeholder="Birth year (YYYY)"
                required
                type="number"
                value={form.birthYear}
                onChange={(e) => setForm({ ...form, birthYear: e.target.value })}
              />
              <Button type="submit" disabled={submitting} className="w-full">
                {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : "Start removal scan"}
              </Button>
            </form>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function RightsSection({
  types,
  onBack,
}: {
  types: RightsRequestType[];
  onBack: () => void;
}) {
  const [selected, setSelected] = useState(types[0]?.id ?? "");
  const [bundleId, setBundleId] = useState("");
  const [userName, setUserName] = useState("");
  const [userEmail, setUserEmail] = useState("");
  const [template, setTemplate] = useState<RightsTemplate | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleGenerate(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      setTemplate(
        await generateRightsRequest({
          bundleId,
          requestType: selected,
          userName,
          userEmail,
        })
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-4">
      <Button variant="ghost" size="sm" onClick={onBack}>
        ← Tools
      </Button>
      <h2 className="text-xl font-bold">Privacy rights letters</h2>

      <Card>
        <CardContent className="p-4">
          <form onSubmit={handleGenerate} className="space-y-3">
            <label className="block text-xs font-medium text-zinc-500">Request type</label>
            <select
              className="w-full rounded-md border border-zinc-200 bg-white px-3 py-2 text-sm dark:border-zinc-700 dark:bg-zinc-900"
              value={selected}
              onChange={(e) => setSelected(e.target.value)}
            >
              {types.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.title}
                </option>
              ))}
            </select>
            <Input
              placeholder="App bundle ID (e.g. com.example.app)"
              required
              value={bundleId}
              onChange={(e) => setBundleId(e.target.value)}
            />
            <Input
              placeholder="Your full name"
              required
              value={userName}
              onChange={(e) => setUserName(e.target.value)}
            />
            <Input
              type="email"
              placeholder="Your email"
              required
              value={userEmail}
              onChange={(e) => setUserEmail(e.target.value)}
            />
            <Button type="submit" disabled={loading} className="w-full">
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : "Generate letter"}
            </Button>
          </form>
        </CardContent>
      </Card>

      {template && (
        <Card>
          <CardContent className="space-y-3 p-4">
            <p className="font-semibold">{template.subject}</p>
            <pre className="max-h-80 overflow-auto whitespace-pre-wrap rounded-lg bg-zinc-50 p-3 text-xs leading-relaxed dark:bg-zinc-900">
              {template.body}
            </pre>
            <Button
              variant="outline"
              className="w-full"
              onClick={() => navigator.clipboard.writeText(template.body)}
            >
              Copy to clipboard
            </Button>
            <p className="text-xs text-zinc-500">{template.recipientHint}</p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
