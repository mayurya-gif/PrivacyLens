"use client";

import { useState } from "react";
import {
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  Hand,
  Radio,
  Scale,
  Search,
  Tag,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { SignalGroup, ThreatSignal } from "@/lib/types";

const TIER_CONFIG = {
  critical: {
    title: "Critical",
    color: "#FF3B30",
    icon: AlertTriangle,
  },
  high: {
    title: "High concern",
    color: "#FF9500",
    icon: AlertTriangle,
  },
  medium: {
    title: "Worth reviewing",
    color: "#FFD60A",
    icon: Scale,
  },
  info: {
    title: "Informational",
    color: "#34C759",
    icon: Tag,
  },
} as const;

function sourceIcon(source: string) {
  switch (source) {
    case "policy_extraction":
      return Search;
    case "sdk_database":
      return Radio;
    case "nutrition_label":
      return Tag;
    case "consistency_check":
      return Scale;
    case "att_framework":
      return Hand;
    default:
      return AlertTriangle;
  }
}

function sourceName(source: string) {
  switch (source) {
    case "policy_extraction":
      return "Privacy policy";
    case "sdk_database":
      return "Tracker database";
    case "nutrition_label":
      return "App Store label";
    case "consistency_check":
      return "Consistency check";
    case "att_framework":
      return "ATT framework";
    default:
      return "Signal";
  }
}

function SignalRow({ signal, accentColor }: { signal: ThreatSignal; accentColor: string }) {
  const [expanded, setExpanded] = useState(false);
  const SourceIcon = sourceIcon(signal.source);

  return (
    <div className="border-b border-zinc-100 last:border-0 dark:border-zinc-800">
      <button
        type="button"
        onClick={() => setExpanded((v) => !v)}
        className="flex w-full items-start gap-3 px-4 py-4 text-left transition hover:bg-zinc-50 dark:hover:bg-zinc-900/40"
      >
        <div
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg"
          style={{ backgroundColor: `${accentColor}20` }}
        >
          <SourceIcon className="h-4 w-4" style={{ color: accentColor }} />
        </div>
        <div className="min-w-0 flex-1">
          <p className="font-medium text-zinc-900 dark:text-zinc-100">{signal.title}</p>
          <p className="text-xs text-zinc-500">{sourceName(signal.source)}</p>
        </div>
        {expanded ? (
          <ChevronUp className="mt-1 h-4 w-4 shrink-0 text-zinc-400" />
        ) : (
          <ChevronDown className="mt-1 h-4 w-4 shrink-0 text-zinc-400" />
        )}
      </button>
      {expanded && (
        <div className="space-y-3 px-4 pb-4 pl-16">
          <p className="text-sm leading-relaxed text-zinc-600 dark:text-zinc-400">
            {signal.description}
          </p>
          {signal.evidence && (
            <blockquote className="rounded-lg bg-zinc-100 px-3 py-2 font-mono text-xs text-zinc-600 dark:bg-zinc-900 dark:text-zinc-400">
              {signal.evidence}
            </blockquote>
          )}
        </div>
      )}
    </div>
  );
}

function TierSection({
  tier,
  signals,
}: {
  tier: keyof typeof TIER_CONFIG;
  signals: ThreatSignal[];
}) {
  const [expanded, setExpanded] = useState(true);
  const config = TIER_CONFIG[tier];
  const Icon = config.icon;

  if (signals.length === 0) return null;

  return (
    <div className="overflow-hidden rounded-xl border border-zinc-200 dark:border-zinc-800">
      <button
        type="button"
        onClick={() => setExpanded((v) => !v)}
        className="flex w-full items-center gap-3 px-4 py-3 text-left hover:bg-zinc-50 dark:hover:bg-zinc-900/40"
      >
        <Icon className="h-4 w-4" style={{ color: config.color }} />
        <span className="text-xs font-semibold uppercase tracking-wide text-zinc-700 dark:text-zinc-300">
          {config.title}
        </span>
        <Badge
          variant="secondary"
          className="ml-auto"
          style={{ color: config.color, backgroundColor: `${config.color}20` }}
        >
          {signals.length}
        </Badge>
        {expanded ? (
          <ChevronUp className="h-4 w-4 text-zinc-400" />
        ) : (
          <ChevronDown className="h-4 w-4 text-zinc-400" />
        )}
      </button>
      {expanded && (
        <div className="border-t border-zinc-200 bg-white dark:border-zinc-800 dark:bg-zinc-950">
          {signals.map((signal) => (
            <SignalRow key={signal.signalKey} signal={signal} accentColor={config.color} />
          ))}
        </div>
      )}
    </div>
  );
}

export function SignalTierView({ group }: { group: SignalGroup }) {
  const total =
    group.critical.length + group.high.length + group.medium.length + group.info.length;

  if (total === 0) return null;

  return (
    <Card>
      <CardHeader>
        <CardTitle>What we found</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <TierSection tier="critical" signals={group.critical} />
        <TierSection tier="high" signals={group.high} />
        <TierSection tier="medium" signals={group.medium} />
        <TierSection tier="info" signals={group.info} />
      </CardContent>
    </Card>
  );
}
