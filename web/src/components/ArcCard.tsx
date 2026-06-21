import type { ReactNode } from "react";
import { Card, CardContent } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";

interface ArcCardProps {
  label: string;
  score: number;
  color: "red" | "amber" | "green";
  description?: string;
  infoAction?: ReactNode;
}

const colorMap = {
  red: { bar: "bg-[#FF375F]", text: "text-[#FF375F]" },
  amber: { bar: "bg-[#FF9F0A]", text: "text-[#FF9500]" },
  green: { bar: "bg-[#30D158]", text: "text-[#34C759]" },
};

export function ArcCard({ label, score, color, description, infoAction }: ArcCardProps) {
  const colors = colorMap[color];
  const pct = Math.round(score * 100);

  return (
    <Card className="border-none bg-zinc-50 shadow-none dark:bg-zinc-900/50">
      <CardContent className="p-4">
        <div className="mb-2 flex items-center justify-between gap-3">
          <div className="flex min-w-0 items-center gap-1.5">
            <span className="text-sm font-medium">{label}</span>
            {infoAction}
          </div>
          <span className={`shrink-0 text-sm font-mono ${colors.text}`}>{pct}%</span>
        </div>
        <Progress value={pct} indicatorClassName={colors.bar} className="mb-2" />
        {description && (
          <p className="text-xs text-zinc-500 dark:text-zinc-400">{description}</p>
        )}
      </CardContent>
    </Card>
  );
}
