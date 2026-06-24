import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function gradeColor(grade: string): string {
  switch (grade) {
    case "A":
      return "#34C759";
    case "B":
      return "#30D158";
    case "C":
      return "#FF9500";
    case "D":
      return "#FF6B00";
    default:
      return "#FF3B30";
  }
}

export function verdictText(grade: string): string {
  switch (grade) {
    case "A":
      return "This app respects your privacy. Minimal data collected, no known trackers.";
    case "B":
      return "Good privacy practices with minor concerns. Generally safe to use.";
    case "C":
      return "Mixed privacy signals. Review what data this app collects before continuing.";
    case "D":
      return "Several privacy concerns. This app collects significant data and shares it widely.";
    default:
      return "Serious privacy risks. This app sells your data or has major policy inconsistencies.";
  }
}

export function displayVerdict(score?: { overallGrade: string; verdict?: string }): string {
  if (score?.verdict) return score.verdict;
  if (score?.overallGrade) return verdictText(score.overallGrade);
  return "";
}
