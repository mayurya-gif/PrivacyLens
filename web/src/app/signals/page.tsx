"use client";

import { useState, useEffect } from "react";

type Signal = {
  signal_key: string;
  tier: string;
  title: string;
  description: string;
  source: string;
  score_penalty: number;
  arc: string;
};

const TIER_COLORS: Record<string, string> = {
  critical: "bg-red-100 text-red-700",
  high: "bg-orange-100 text-orange-700",
  medium: "bg-amber-100 text-amber-700",
  info: "bg-green-100 text-green-700",
};

const ARC_LABELS: Record<string, string> = {
  collection: "Data collection",
  sharing: "Third-party sharing",
  consistency: "Policy clarity",
};

export default function SignalDictionaryPage() {
  const [signals, setSignals] = useState<Signal[]>([]);
  const [query, setQuery] = useState("");
  const [tierFilter, setTierFilter] = useState("all");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch("/api/signals/catalogue")
      .then((r) => r.json())
      .then((data) => {
        setSignals(data.signals || []);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  const filtered = signals.filter((s) => {
    const matchesTier = tierFilter === "all" || s.tier === tierFilter;
    const matchesQuery =
      !query ||
      s.title.toLowerCase().includes(query.toLowerCase()) ||
      s.description.toLowerCase().includes(query.toLowerCase()) ||
      s.signal_key.toLowerCase().includes(query.toLowerCase());
    return matchesTier && matchesQuery;
  });

  return (
    <main className="max-w-3xl mx-auto px-4 py-12 pb-24">
      <h1 className="text-3xl font-semibold tracking-tight mb-2">Signal dictionary</h1>
      <p className="text-zinc-500 text-sm mb-6">
        Every signal PrivacyLens detects, with its detection logic, penalty weight,
        and source. Developers can use this to understand what would trigger each signal
        before submitting a correction request.
      </p>

      <div className="flex gap-3 mb-6">
        <input
          type="search"
          placeholder="Search signals…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          className="flex-1 text-sm px-3 py-2 border border-zinc-300 rounded-lg
                     bg-white focus:outline-none focus:ring-2 focus:ring-zinc-400"
        />
        <select
          value={tierFilter}
          onChange={(e) => setTierFilter(e.target.value)}
          className="text-sm px-3 py-2 border border-zinc-300 rounded-lg bg-white"
        >
          <option value="all">All tiers</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="info">Info</option>
        </select>
      </div>

      {loading && <p className="text-sm text-zinc-400">Loading signals…</p>}

      <div className="space-y-3">
        {filtered.map((signal) => (
          <div
            key={signal.signal_key}
            className="border border-zinc-200 rounded-xl overflow-hidden"
          >
            <div className="flex items-center gap-3 px-4 py-3 bg-zinc-50">
              <span
                className={`text-xs font-semibold px-2 py-0.5 rounded-full ${
                  TIER_COLORS[signal.tier] || ""
                }`}
              >
                {signal.tier}
              </span>
              <span className="text-sm font-medium">{signal.title}</span>
              <span className="ml-auto text-xs text-zinc-400 font-mono">
                {signal.signal_key}
              </span>
            </div>
            <div className="px-4 py-3 space-y-2">
              <p className="text-sm text-zinc-600 leading-relaxed">
                {signal.description}
              </p>
              <div className="flex gap-4 text-xs text-zinc-400">
                <span>Arc: {ARC_LABELS[signal.arc] || signal.arc}</span>
                <span>
                  {signal.score_penalty > 0
                    ? `Penalty: −${signal.score_penalty} pts`
                    : "Informational — no penalty"}
                </span>
                <span>Source: {signal.source.replace("_", " ")}</span>
              </div>
            </div>
          </div>
        ))}
        {!loading && filtered.length === 0 && (
          <p className="text-sm text-zinc-400 text-center py-8">
            No signals match your search.
          </p>
        )}
      </div>
    </main>
  );
}
