import type { AppProfile, KpiScoreBreakdown, ScoreBreakdown, SdkMatch } from "./types";

export type KpiId =
  | "data_collected"
  | "sharing"
  | "transparency"
  | "high_risk_trackers"
  | "sells_data";

export interface KpiInsight {
  id: KpiId;
  title: string;
  summary: string;
  bullets: string[];
  details: { label: string; value: string }[];
  calculation?: KpiScoreBreakdown;
  /** Non-scoring SDKs shown for transparency (e.g. analytics). */
  informationalSdkList?: { title: string; items: string[]; footnote?: string };
}

function formatAnalyticsSdk(sdk: SdkMatch): string {
  const name = sdk.sdkName ?? sdk.dataSharedWith ?? "Unknown";
  if (sdk.dataSharedWith && sdk.dataSharedWith !== sdk.sdkName) {
    return `${name} (data to ${sdk.dataSharedWith})`;
  }
  return name;
}

function pct(score: number): string {
  return `${Math.round(score * 100)}%`;
}

function collectionSummary(score: number): string {
  if (score >= 0.8) return "This app collects relatively little personal data.";
  if (score >= 0.5) return "This app collects a moderate amount of personal data.";
  return "This app collects extensive personal data, including sensitive categories.";
}

function sharingSummary(score: number): string {
  if (score >= 0.8) return "Limited third-party sharing detected.";
  if (score >= 0.5) return "Some third-party sharing or ad-related data flows are present.";
  return "Significant third-party sharing, including high-risk trackers or data sales.";
}

function transparencySummary(score: number): string {
  if (score >= 0.8) return "App Store disclosures and privacy policy appear aligned.";
  if (score >= 0.5) return "Some gaps exist between what the app declares and its policy.";
  return "Major inconsistencies found between App Store label and privacy policy.";
}

function breakdownForKpi(
  breakdown: ScoreBreakdown | undefined,
  id: KpiId
): KpiScoreBreakdown | undefined {
  if (!breakdown) return undefined;

  switch (id) {
    case "data_collected":
      return breakdown.collection;
    case "sharing":
      return breakdown.sharing;
    case "transparency":
      return breakdown.transparency;
    case "high_risk_trackers":
    case "sells_data":
      return breakdown.sharing;
    default:
      return undefined;
  }
}

function metricCalculation(
  breakdown: ScoreBreakdown | undefined,
  id: "high_risk_trackers" | "sells_data",
  score: AppProfile["riskScore"]
): KpiScoreBreakdown | undefined {
  const sharing = breakdown?.sharing;
  if (!sharing || !score) return undefined;

  if (id === "high_risk_trackers") {
    const lines = sharing.lines.filter((line) =>
      line.label.toLowerCase().includes("high-risk")
    );
    const points = lines.reduce((sum, line) => sum + line.points, 0);
    return {
      riskPoints: points,
      maxRiskPoints: 15,
      score: score.sharingScore,
      scorePercent: Math.round(score.sharingScore * 100),
      formula: "Each high-risk tracker adds 5 risk points to Sharing (max 15 pts).",
      lines:
        lines.length > 0
          ? lines
          : [{ label: "No high-risk tracker penalty applied", points: 0 }],
    };
  }

  const lines = sharing.lines.filter((line) =>
    line.label.toLowerCase().includes("data sale")
  );
  const points = lines.reduce((sum, line) => sum + line.points, 0);
  return {
    riskPoints: points,
    maxRiskPoints: 20,
    score: score.sharingScore,
    scorePercent: Math.round(score.sharingScore * 100),
    formula: "Data sale disclosure adds 20 risk points to the Sharing score.",
    lines:
      lines.length > 0
        ? lines
        : [{ label: "No data sale penalty applied", points: 0 }],
  };
}

export function buildKpiInsights(profile: AppProfile): Record<KpiId, KpiInsight> {
  const score = profile.riskScore!;
  const breakdown = profile.scoreBreakdown;
  const signals = profile.policySignals;
  const highRisk = profile.sdkMatches.filter((s) => s.riskLevel === "high");
  const analyticsSdks = profile.analyticsSdks ?? [];
  const linkedTypes = profile.dataTypes.filter((d) => d.linked);
  const criticalFlags = profile.discrepancies.filter((d) => d.severity === "critical");

  const dataCollected: KpiInsight = {
    id: "data_collected",
    title: "Data collected",
    summary: collectionSummary(score.collectionScore),
    bullets: [
      "Each sensitive App Store data type adds risk points (up to 40 total).",
      "Cross-app tracking adds 15 risk points when declared.",
      "Higher percentages mean fewer sensitive types and less tracking.",
    ],
    calculation: breakdownForKpi(breakdown, "data_collected"),
    details: [
      { label: "Score", value: pct(score.collectionScore) },
      {
        label: "Data types disclosed",
        value:
          profile.dataTypes.length > 0
            ? profile.dataTypes.map((d) => d.name).join(", ")
            : "None listed on App Store label",
      },
      {
        label: "Linked to identity",
        value:
          linkedTypes.length > 0
            ? linkedTypes.map((d) => d.name).join(", ")
            : "None declared as linked",
      },
    ],
  };

  const sharing: KpiInsight = {
    id: "sharing",
    title: "Shared with others",
    summary: sharingSummary(score.sharingScore),
    bullets: [
      "Data sale disclosures, high-risk SDKs, and international transfers add risk points.",
      "Maximum sharing risk is capped at 40 points before converting to a percentage.",
      "Analytics SDKs collect usage data but carry no threat penalty — listed below for transparency.",
      "Higher percentages mean less third-party sharing exposure.",
    ],
    calculation: breakdownForKpi(breakdown, "sharing"),
    details: [
      { label: "Score", value: pct(score.sharingScore) },
      { label: "Third-party SDKs detected", value: String(profile.sdkMatches.length) },
      { label: "High-risk trackers", value: String(score.highRiskSdks) },
      {
        label: "Analytics SDKs",
        value:
          analyticsSdks.length > 0
            ? `${analyticsSdks.length} detected (informational only)`
            : "None detected",
      },
      {
        label: "Named in policy",
        value:
          signals?.namedThirdParties && signals.namedThirdParties.length > 0
            ? signals.namedThirdParties.join(", ")
            : "None identified",
      },
      {
        label: "International transfers",
        value: signals?.transfersInternationally ? "Disclosed in policy" : "Not disclosed",
      },
    ],
    informationalSdkList:
      analyticsSdks.length > 0
        ? {
            title: "Analytics SDKs (not scored as threats)",
            items: analyticsSdks.map(formatAnalyticsSdk),
            footnote:
              "These tools measure app usage and performance. They are listed for transparency and do not reduce the sharing score.",
          }
        : undefined,
  };

  const transparency: KpiInsight = {
    id: "transparency",
    title: "Transparency",
    summary: transparencySummary(score.consistencyScore),
    bullets: [
      "Each critical label/policy mismatch adds 8 risk points (max 16).",
      "Missing opt-out language adds 4 risk points.",
      "Maximum transparency risk is capped at 20 points before converting to a percentage.",
    ],
    calculation: breakdownForKpi(breakdown, "transparency"),
    details: [
      { label: "Score", value: pct(score.consistencyScore) },
      { label: "Critical inconsistencies", value: String(criticalFlags.length) },
      {
        label: "Opt-out available",
        value: signals?.hasOptOut ? "Yes — per policy" : "No — or not stated",
      },
      {
        label: "Issues found",
        value:
          profile.discrepancies.length > 0
            ? profile.discrepancies.map((d) => d.description).filter(Boolean).join("; ")
            : "No discrepancies detected",
      },
    ],
  };

  const highRiskTrackers: KpiInsight = {
    id: "high_risk_trackers",
    title: "High-risk trackers",
    summary:
      score.highRiskSdks === 0
        ? "No high-risk advertising or fingerprinting SDKs were matched."
        : `${score.highRiskSdks} high-risk tracker${score.highRiskSdks === 1 ? "" : "s"} matched against known databases.`,
    bullets: [
      "Count of SDKs classified as high-risk (advertising, profiling, fingerprinting).",
      "Each high-risk tracker adds 5 risk points toward the Sharing score (max 15).",
      "Trackers not listed on the App Store label are flagged as discrepancies.",
    ],
    calculation: metricCalculation(breakdown, "high_risk_trackers", score),
    details: [
      { label: "Count", value: String(score.highRiskSdks) },
      {
        label: "Matched trackers",
        value:
          highRisk.length > 0
            ? highRisk
                .map((s) => `${s.sdkName ?? "Unknown"} (${s.trackerCategory ?? "unknown"})`)
                .join(", ")
            : "None detected",
      },
      {
        label: "Sharing impact",
        value: `${Math.min(score.highRiskSdks * 5, 15)} / 15 risk pts`,
      },
    ],
  };

  const sellsData: KpiInsight = {
    id: "sells_data",
    title: "Sells data",
    summary: score.sellsData
      ? "The privacy policy discloses sale or monetization of personal data."
      : "No explicit data sale language was found in the privacy policy.",
    bullets: [
      "Boolean signal from privacy policy NLP analysis.",
      "When true, adds 20 risk points toward the Sharing score.",
      "Undisclosed sales also trigger critical transparency flags.",
    ],
    calculation: metricCalculation(breakdown, "sells_data", score),
    details: [
      { label: "Policy states sale", value: score.sellsData ? "Yes" : "No" },
      {
        label: "Sharing impact",
        value: score.sellsData ? "20 / 20 risk pts" : "0 / 20 risk pts",
      },
      {
        label: "Retention period",
        value: signals?.retentionPeriod ?? "Not stated",
      },
      {
        label: "Do-not-sell opt-out",
        value: signals?.hasOptOut ? "Available" : "Not found or not stated",
      },
    ],
  };

  return {
    data_collected: dataCollected,
    sharing,
    transparency,
    high_risk_trackers: highRiskTrackers,
    sells_data: sellsData,
  };
}
