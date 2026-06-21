import { Shield, ShieldAlert, ShieldCheck, ShieldX } from "lucide-react";
import { gradeColor } from "@/lib/utils";

interface VerdictBannerProps {
  verdict: string;
  grade: string;
}

function gradeIcon(grade: string) {
  switch (grade) {
    case "A":
      return ShieldCheck;
    case "B":
      return Shield;
    case "C":
      return ShieldAlert;
    default:
      return ShieldX;
  }
}

export function VerdictBanner({ verdict, grade }: VerdictBannerProps) {
  const color = gradeColor(grade);
  const Icon = gradeIcon(grade);

  return (
    <div
      className="mb-8 flex gap-4 rounded-2xl border p-4"
      style={{
        backgroundColor: `${color}14`,
        borderColor: `${color}40`,
      }}
    >
      <Icon className="mt-0.5 h-6 w-6 shrink-0" style={{ color }} />
      <p className="text-sm leading-relaxed text-zinc-800 dark:text-zinc-200">{verdict}</p>
    </div>
  );
}
