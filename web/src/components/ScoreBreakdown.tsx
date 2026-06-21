"use client";

import { useMemo, useState } from "react";
import { Info } from "lucide-react";
import { ArcCard } from "@/components/ArcCard";
import { KpiInfoModal } from "@/components/KpiInfoModal";
import { Card, CardContent } from "@/components/ui/card";
import { buildKpiInsights, type KpiId, type KpiInsight } from "@/lib/kpi-insights";
import type { AppProfile } from "@/lib/types";

interface ScoreBreakdownProps {
  profile: AppProfile;
}

function InfoButton({
  label,
  onClick,
}: {
  label: string;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="rounded-full p-0.5 text-zinc-400 transition-colors hover:bg-zinc-200 hover:text-zinc-700 dark:hover:bg-zinc-700 dark:hover:text-zinc-200"
      aria-label={`More about ${label}`}
    >
      <Info className="h-4 w-4" />
    </button>
  );
}

function MetricCard({
  label,
  value,
  valueClassName,
  subtitle,
  onInfo,
}: {
  label: string;
  value: string;
  valueClassName?: string;
  subtitle?: string;
  onInfo: () => void;
}) {
  return (
    <Card className="border-none bg-zinc-50 shadow-none dark:bg-zinc-900/50">
      <CardContent className="p-4">
        <div className="mb-1 flex items-center justify-between gap-2">
          <div className="flex items-center gap-1.5">
            <span className="text-sm font-medium">{label}</span>
            <InfoButton label={label} onClick={onInfo} />
          </div>
          <span className={`text-sm font-mono font-medium ${valueClassName ?? ""}`}>
            {value}
          </span>
        </div>
        {subtitle && (
          <p className="text-xs text-zinc-500 dark:text-zinc-400">{subtitle}</p>
        )}
      </CardContent>
    </Card>
  );
}

export function ScoreBreakdown({ profile }: ScoreBreakdownProps) {
  const score = profile.riskScore!;
  const insights = useMemo(() => buildKpiInsights(profile), [profile]);
  const [activeInsight, setActiveInsight] = useState<KpiInsight | null>(null);

  function openInsight(id: KpiId) {
    setActiveInsight(insights[id]);
  }

  const highRiskSubtitle =
    score.highRiskSdks === 0
      ? "No high-risk trackers matched"
      : `${score.highRiskSdks} advertising or fingerprinting SDK${score.highRiskSdks === 1 ? "" : "s"}`;

  const sellsSubtitle = score.sellsData
    ? "Policy discloses data sale"
    : "No sale language found in policy";

  return (
    <>
      <section className="mb-12 space-y-4">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div className="relative">
            <div className="absolute right-3 top-3 z-10">
              <InfoButton
                label="Data collected"
                onClick={() => openInsight("data_collected")}
              />
            </div>
            <ArcCard label="Data collected" score={score.collectionScore} color="red" />
          </div>
          <div className="relative">
            <div className="absolute right-3 top-3 z-10">
              <InfoButton label="Sharing" onClick={() => openInsight("sharing")} />
            </div>
            <ArcCard label="Shared with others" score={score.sharingScore} color="amber" />
          </div>
          <div className="relative">
            <div className="absolute right-3 top-3 z-10">
              <InfoButton
                label="Policy transparency"
                onClick={() => openInsight("transparency")}
              />
            </div>
            <ArcCard
              label="Policy transparency"
              score={score.consistencyScore}
              color="green"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <MetricCard
            label="High-risk trackers"
            value={String(score.highRiskSdks)}
            valueClassName={score.highRiskSdks > 0 ? "text-red-500" : "text-emerald-600"}
            subtitle={highRiskSubtitle}
            onInfo={() => openInsight("high_risk_trackers")}
          />
          <MetricCard
            label="Sells data"
            value={score.sellsData ? "Yes" : "No"}
            valueClassName={score.sellsData ? "text-red-500" : ""}
            subtitle={sellsSubtitle}
            onInfo={() => openInsight("sells_data")}
          />
        </div>
      </section>

      <KpiInfoModal insight={activeInsight} onClose={() => setActiveInsight(null)} />
    </>
  );
}
