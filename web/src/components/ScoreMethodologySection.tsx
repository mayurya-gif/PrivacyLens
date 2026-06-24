"use client";

import { useState } from "react";
import { ChevronDown, ChevronUp, Calculator } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  KPI_METHODOLOGY,
  OVERALL_GRADE_METHODOLOGY,
  methodologyForProfile,
} from "@/lib/kpi-methodology";
import type { AppProfile } from "@/lib/types";

interface ScoreMethodologySectionProps {
  profile: AppProfile;
}

function MethodologyAccordionItem({
  title,
  summary,
  formula,
  maxRiskPoints,
  weight,
  dataSources,
  scoringRules,
  appScore,
  appBreakdown,
  defaultOpen = false,
}: {
  title: string;
  summary: string;
  formula: string;
  maxRiskPoints?: number;
  weight?: string;
  dataSources: string[];
  scoringRules: string[];
  appScore?: string;
  appBreakdown?: { label: string; points: number }[];
  defaultOpen?: boolean;
}) {
  const [open, setOpen] = useState(defaultOpen);

  return (
    <div className="border-b border-zinc-200 last:border-0 dark:border-zinc-800">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-start gap-3 px-4 py-4 text-left transition hover:bg-zinc-50 dark:hover:bg-zinc-900/40"
      >
        <div className="min-w-0 flex-1">
          <div className="flex items-center justify-between gap-3">
            <p className="font-medium text-zinc-900 dark:text-zinc-100">{title}</p>
            {appScore !== undefined && (
              <span className="shrink-0 font-mono text-sm text-zinc-500">{appScore}</span>
            )}
          </div>
          <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">{summary}</p>
        </div>
        {open ? (
          <ChevronUp className="mt-1 h-4 w-4 shrink-0 text-zinc-400" />
        ) : (
          <ChevronDown className="mt-1 h-4 w-4 shrink-0 text-zinc-400" />
        )}
      </button>

      {open && (
        <div className="space-y-4 px-4 pb-4 pl-4">
          <div className="rounded-lg bg-zinc-100 px-3 py-2 dark:bg-zinc-900">
            <p className="text-xs font-medium uppercase tracking-wide text-zinc-500">
              Formula
            </p>
            <p className="mt-1 font-mono text-sm text-zinc-800 dark:text-zinc-200">
              {formula}
            </p>
            {(maxRiskPoints !== undefined || weight) && (
              <p className="mt-2 text-xs text-zinc-500">
                {maxRiskPoints !== undefined && `Max risk points: ${maxRiskPoints}`}
                {maxRiskPoints !== undefined && weight && " · "}
                {weight}
              </p>
            )}
          </div>

          {appBreakdown && appBreakdown.length > 0 && (
            <div>
              <p className="mb-2 text-xs font-medium uppercase tracking-wide text-zinc-500">
                This app&apos;s risk points
              </p>
              <ul className="space-y-1.5">
                {appBreakdown.map((line) => (
                  <li
                    key={line.label}
                    className="flex justify-between gap-3 text-sm text-zinc-700 dark:text-zinc-300"
                  >
                    <span>{line.label}</span>
                    <span className="shrink-0 font-mono">+{line.points} pts</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div>
            <p className="mb-2 text-xs font-medium uppercase tracking-wide text-zinc-500">
              Data sources
            </p>
            <ul className="space-y-1">
              {dataSources.map((source) => (
                <li
                  key={source}
                  className="flex gap-2 text-sm text-zinc-600 dark:text-zinc-400"
                >
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-zinc-400" />
                  {source}
                </li>
              ))}
            </ul>
          </div>

          <div>
            <p className="mb-2 text-xs font-medium uppercase tracking-wide text-zinc-500">
              How points are assigned
            </p>
            <ul className="space-y-1">
              {scoringRules.map((rule) => (
                <li
                  key={rule}
                  className="flex gap-2 text-sm text-zinc-600 dark:text-zinc-400"
                >
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-zinc-400" />
                  {rule}
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}

export function ScoreMethodologySection({ profile }: ScoreMethodologySectionProps) {
  const entries = methodologyForProfile(profile);
  const grade = profile.riskScore?.overallGrade;

  return (
    <Card className="mb-12">
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-lg">
          <Calculator className="h-5 w-5 text-zinc-500" />
          How scores are calculated
        </CardTitle>
        <p className="text-sm text-zinc-500 dark:text-zinc-400">
          PrivacyLens uses a signal-driven model. Detected threat signals add risk points
          to three arcs; each arc converts to a percentage where 100% is best.
        </p>
      </CardHeader>
      <CardContent className="p-0">
        <div className="border-t border-zinc-200 dark:border-zinc-800">
          <MethodologyAccordionItem
            title={OVERALL_GRADE_METHODOLOGY.title}
            summary={OVERALL_GRADE_METHODOLOGY.summary}
            formula={OVERALL_GRADE_METHODOLOGY.formula}
            dataSources={[
              "Weighted combination of Data collected, Shared with others, and Policy transparency",
            ]}
            scoringRules={OVERALL_GRADE_METHODOLOGY.thresholds.map(
              (t) => `Grade ${t.grade}: overall score ≥ ${t.minPercent}%`
            )}
            appScore={grade}
            defaultOpen
          />

          {entries.map(({ item, appScore, appBreakdown }) => (
            <MethodologyAccordionItem
              key={item.id}
              title={item.title}
              summary={item.summary}
              formula={item.formula}
              maxRiskPoints={item.maxRiskPoints}
              weight={item.weight}
              dataSources={item.dataSources}
              scoringRules={item.scoringRules}
              appScore={appScore}
              appBreakdown={appBreakdown}
            />
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
