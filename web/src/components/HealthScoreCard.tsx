"use client";

import { useEffect, useState } from "react";
import { Lightbulb } from "lucide-react";
import type { HealthScore } from "@/lib/types";
import { Card, CardContent } from "@/components/ui/card";
import { gradeColor, cn } from "@/lib/utils";

interface HealthScoreCardProps {
  health: HealthScore;
  isBlurred?: boolean;
  onUpgrade?: () => void;
}

export function HealthScoreCard({ health, isBlurred, onUpgrade }: HealthScoreCardProps) {
  const [animated, setAnimated] = useState(false);

  useEffect(() => {
    const t = requestAnimationFrame(() => setAnimated(true));
    return () => cancelAnimationFrame(t);
  }, []);

  const pct = animated ? health.score / 100 : 0;
  const color = gradeColor(health.grade);

  return (
    <Card
      className={cn(
        "overflow-hidden",
        isBlurred && onUpgrade && "cursor-pointer transition hover:shadow-md"
      )}
      onClick={isBlurred ? onUpgrade : undefined}
    >
      <CardContent className="p-0">
        <div className={cn("flex gap-5 p-4", isBlurred && "blur-[3px] select-none")}>
          <div className="relative h-20 w-20 shrink-0">
            <svg className="h-20 w-20 -rotate-90" viewBox="0 0 80 80">
              <circle cx="40" cy="40" r="34" fill="none" stroke="#e5e5ea" strokeWidth="6" />
              <circle
                cx="40"
                cy="40"
                r="34"
                fill="none"
                stroke={color}
                strokeWidth="6"
                strokeLinecap="round"
                strokeDasharray={`${2 * Math.PI * 34}`}
                strokeDashoffset={`${2 * Math.PI * 34 * (1 - pct)}`}
                className="transition-all duration-700 ease-out"
              />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-2xl font-bold" style={{ color }}>
                {health.score}
              </span>
              <span className="text-[10px] text-zinc-500">/ 100</span>
            </div>
          </div>
          <div className="min-w-0 flex-1">
            <p className="text-xs text-zinc-500">Your privacy health</p>
            <p className="mt-1 text-sm leading-snug">{health.topRisk}</p>
            <p className="mt-1 text-xs text-zinc-500">{health.appsScanned} apps scanned</p>
          </div>
        </div>

        <div className="border-t border-zinc-100 dark:border-zinc-800">
          <div className={cn("flex gap-2.5 p-4", isBlurred && "blur-[3px] select-none")}>
            <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-[#FF9500]" />
            <p className="text-xs leading-relaxed text-zinc-600 dark:text-zinc-400">
              {health.improvementTip}
            </p>
          </div>
        </div>

        {isBlurred && (
          <p className="px-4 pb-4 text-center text-xs font-medium text-[#007AFF]">
            Upgrade to PrivacyLens Pro for your full privacy health score
          </p>
        )}
      </CardContent>
    </Card>
  );
}
