import { cn, gradeColor } from "@/lib/utils";
import type { RiskScore } from "@/lib/types";

interface GradeRingProps {
  score: RiskScore;
  size?: number;
  className?: string;
}

function RingArc({
  progress,
  color,
  diameter,
  strokeWidth,
}: {
  progress: number;
  color: string;
  diameter: number;
  strokeWidth: number;
}) {
  const radius = (diameter - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.min(Math.max(progress, 0), 1);
  const offset = circumference * (1 - clamped);

  return (
    <svg
      width={diameter}
      height={diameter}
      className="absolute inset-0 m-auto"
      style={{ transform: "rotate(-90deg)" }}
    >
      <circle
        cx={diameter / 2}
        cy={diameter / 2}
        r={radius}
        fill="none"
        stroke={color}
        strokeOpacity={0.15}
        strokeWidth={strokeWidth}
      />
      <circle
        cx={diameter / 2}
        cy={diameter / 2}
        r={radius}
        fill="none"
        stroke={color}
        strokeWidth={strokeWidth}
        strokeLinecap="round"
        strokeDasharray={circumference}
        strokeDashoffset={offset}
      />
    </svg>
  );
}

export function GradeRing({ score, size = 120, className }: GradeRingProps) {
  const ringWidth = Math.max(size * 0.1, 4);
  const ringSpacing = size * 0.04;
  const outer = size;
  const middle = size - (ringWidth + ringSpacing) * 2;
  const inner = size - (ringWidth + ringSpacing) * 4;

  return (
    <div
      className={cn("relative shrink-0", className)}
      style={{ width: size, height: size }}
      aria-label={`Privacy grade ${score.overallGrade}`}
    >
      <RingArc
        progress={score.collectionScore}
        color="#FF375F"
        diameter={outer}
        strokeWidth={ringWidth}
      />
      <RingArc
        progress={score.sharingScore}
        color="#FF9F0A"
        diameter={middle}
        strokeWidth={ringWidth}
      />
      <RingArc
        progress={score.consistencyScore}
        color="#30D158"
        diameter={inner}
        strokeWidth={ringWidth}
      />
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span
          className="font-bold leading-none"
          style={{ fontSize: size * 0.32, color: gradeColor(score.overallGrade) }}
        >
          {score.overallGrade}
        </span>
        {size >= 100 && (
          <span className="mt-0.5 text-xs text-zinc-500">grade</span>
        )}
      </div>
    </div>
  );
}
