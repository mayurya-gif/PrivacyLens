"use client";

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import type { RiskScore } from "@/lib/types";

interface ScoreHistoryChartProps {
  history: RiskScore[];
}

function formatDate(iso?: string) {
  if (!iso) return "";
  return new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

export function ScoreHistoryChart({ history }: ScoreHistoryChartProps) {
  if (history.length < 2) return null;

  const data = history.map((entry) => ({
    date: formatDate(entry.computedAt),
    score: Math.round(entry.overallScore * 100),
    grade: entry.overallGrade,
  }));

  return (
    <section className="rounded-2xl border border-zinc-200 bg-white p-6 dark:border-zinc-800 dark:bg-zinc-900">
      <h2 className="mb-4 text-sm font-semibold uppercase tracking-wide text-zinc-500">
        Score history
      </h2>
      <div className="h-48 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" className="stroke-zinc-200 dark:stroke-zinc-700" />
            <XAxis dataKey="date" tick={{ fontSize: 11 }} stroke="#8E8E93" />
            <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} stroke="#8E8E93" />
            <Tooltip
              formatter={(value, _name, item) => [
                `Grade ${item.payload.grade} (${value}%)`,
                "Privacy score",
              ]}
            />
            <Line
              type="monotone"
              dataKey="score"
              stroke="#34C759"
              strokeWidth={2}
              dot={{ r: 3 }}
              activeDot={{ r: 5 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
