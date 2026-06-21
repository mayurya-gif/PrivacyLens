import type { KpiId } from "./kpi-insights";
import type { AppProfile } from "./types";

export interface KpiMethodologyItem {
  id: KpiId | "overall_grade";
  title: string;
  summary: string;
  formula: string;
  maxRiskPoints?: number;
  weight?: string;
  dataSources: string[];
  scoringRules: string[];
}

export const OVERALL_GRADE_METHODOLOGY = {
  title: "Overall privacy grade",
  summary:
    "The letter grade combines three arc scores using fixed weights. Higher is better.",
  formula: "Overall = (Collection × 40%) + (Sharing × 40%) + (Transparency × 20%)",
  thresholds: [
    { grade: "A", minPercent: 80 },
    { grade: "B", minPercent: 65 },
    { grade: "C", minPercent: 50 },
    { grade: "D", minPercent: 35 },
    { grade: "F", minPercent: 0 },
  ],
};

export const KPI_METHODOLOGY: KpiMethodologyItem[] = [
  {
    id: "data_collected",
    title: "Data collected",
    summary:
      "Measures how much personal data the app gathers based on App Store nutrition label disclosures and detected collection signals.",
    formula: "Score = 100% − (collection risk points ÷ 40 × 100%)",
    maxRiskPoints: 40,
    weight: "40% of overall grade",
    dataSources: [
      "App Store privacy nutrition label",
      "Declared data types and linkage (linked vs. not linked)",
      "ATT cross-app tracking declaration",
    ],
    scoringRules: [
      "Precise location linked to identity — up to 10 pts",
      "Contacts or browsing history collected — up to 7 pts",
      "Health or financial data shared — counted under Sharing arc",
      "Risk points from fired collection signals are summed and capped at 40",
      "100% means no collection penalties detected",
    ],
  },
  {
    id: "sharing",
    title: "Shared with others",
    summary:
      "Measures third-party data sharing, advertising trackers, and data sale disclosures.",
    formula: "Score = 100% − (sharing risk points ÷ 40 × 100%)",
    maxRiskPoints: 40,
    weight: "40% of overall grade",
    dataSources: [
      "Privacy policy NLP extraction",
      "Declared and detected third-party SDKs",
      "Tracker database cross-reference (Exodus, DuckDuckGo)",
      "App Store tracking domains",
    ],
    scoringRules: [
      "Data sold to third parties — up to 20 pts",
      "High-risk ad SDK detected — up to 12 pts",
      "Fingerprinting SDK — up to 20 pts",
      "International transfer without safeguards — up to 8 pts",
      "Analytics SDKs are listed for transparency but carry 0 penalty",
      "Risk points are summed and capped at 40",
    ],
  },
  {
    id: "transparency",
    title: "Policy transparency",
    summary:
      "Measures consistency between the App Store label, privacy policy, and declared practices.",
    formula: "Score = 100% − (transparency risk points ÷ 20 × 100%)",
    maxRiskPoints: 20,
    weight: "20% of overall grade",
    dataSources: [
      "Privacy policy text analysis",
      "App Store label vs. policy consistency checks",
      "Opt-out and deletion mechanism detection",
    ],
    scoringRules: [
      "Label vs. policy mismatch — up to 20 pts",
      "No data deletion mechanism — up to 16 pts",
      "Indefinite data retention — up to 10 pts",
      "Policy can change without notice — up to 6 pts",
      "Risk points are summed and capped at 20",
    ],
  },
  {
    id: "high_risk_trackers",
    title: "High-risk trackers",
    summary:
      "A count of advertising, profiling, and fingerprinting SDKs matched against known tracker databases. This count feeds into the Sharing score via threat signals.",
    formula: "Each matched high-risk SDK contributes to Sharing arc penalties (via signals, not a separate percentage).",
    dataSources: [
      "App-declared SDK list from privacy manifest",
      "Tracking domains on nutrition label",
      "Exodus Privacy and DuckDuckGo tracker databases",
    ],
    scoringRules: [
      "SDKs classified as advertising, profiling, or fingerprinting are high-risk",
      "High-risk ad SDK signal adds up to 12 pts to Sharing",
      "Fingerprinting SDK signal adds up to 20 pts to Sharing",
      "Undeclared high-risk trackers trigger transparency discrepancies",
      "This metric is a count — the Sharing arc percentage reflects the penalty",
    ],
  },
  {
    id: "sells_data",
    title: "Sells data",
    summary:
      "Whether the privacy policy explicitly discloses sale or monetization of personal data to third parties.",
    formula: "If disclosed → data_sold signal fires → up to 20 pts added to Sharing arc.",
    dataSources: ["Privacy policy NLP extraction"],
    scoringRules: [
      "Yes — policy contains sale/broker/monetization language",
      "No — no explicit sale language found",
      "When Yes, adds up to 20 risk points to the Sharing score",
      "Undisclosed sales also trigger critical transparency flags",
      "This is a boolean flag; the Sharing arc percentage reflects the penalty",
    ],
  },
];

export function methodologyForProfile(profile: AppProfile): {
  item: KpiMethodologyItem;
  appScore?: string;
  appBreakdown?: { label: string; points: number }[];
}[] {
  const score = profile.riskScore;
  const breakdown = profile.scoreBreakdown;
  if (!score) return KPI_METHODOLOGY.map((item) => ({ item }));

  const scoreMap: Record<string, number> = {
    data_collected: score.collectionScore,
    sharing: score.sharingScore,
    transparency: score.consistencyScore,
  };

  const breakdownMap: Record<string, { label: string; points: number }[] | undefined> = {
    data_collected: breakdown?.collection.lines,
    sharing: breakdown?.sharing.lines,
    transparency: breakdown?.transparency.lines,
    high_risk_trackers: breakdown?.sharing.lines.filter((l) =>
      l.label.toLowerCase().includes("ad sdk") ||
      l.label.toLowerCase().includes("fingerprint")
    ),
    sells_data: breakdown?.sharing.lines.filter((l) =>
      l.label.toLowerCase().includes("sold")
    ),
  };

  return KPI_METHODOLOGY.map((item) => ({
    item,
    appScore:
      item.id === "high_risk_trackers"
        ? String(score.highRiskSdks)
        : item.id === "sells_data"
          ? score.sellsData ? "Yes" : "No"
          : item.id in scoreMap
            ? `${Math.round(scoreMap[item.id] * 100)}%`
            : undefined,
    appBreakdown: breakdownMap[item.id],
  }));
}
