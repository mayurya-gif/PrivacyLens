import type { AppProfile } from "./types";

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

export function buildKpiInsights(profile: AppProfile): Record<KpiId, KpiInsight> {
  const score = profile.riskScore!;
  const signals = profile.policySignals;
  const highRisk = profile.sdkMatches.filter((s) => s.riskLevel === "high");
  const linkedTypes = profile.dataTypes.filter((d) => d.linked);
  const criticalFlags = profile.discrepancies.filter((d) => d.severity === "critical");

  const dataCollected: KpiInsight = {
    id: "data_collected",
    title: "Data collected",
    summary: collectionSummary(score.collectionScore),
    bullets: [
      "Based on the App Store Privacy Nutrition Label — what the developer declares publicly.",
      "Higher scores mean fewer sensitive data types are collected or linked to you.",
      "Linked data can be tied to your identity across apps and websites.",
    ],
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
    title: "Sharing",
    summary: sharingSummary(score.sharingScore),
    bullets: [
      "Measures how much data may be shared with third parties, ad networks, or partners.",
      "High-risk SDKs (advertising, fingerprinting) increase this score's risk.",
      "International data transfers and undisclosed trackers also reduce the score.",
    ],
    details: [
      { label: "Score", value: pct(score.sharingScore) },
      { label: "Third-party SDKs detected", value: String(profile.sdkMatches.length) },
      { label: "High-risk trackers", value: String(score.highRiskSdks) },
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
  };

  const transparency: KpiInsight = {
    id: "transparency",
    title: "Transparency",
    summary: transparencySummary(score.consistencyScore),
    bullets: [
      "Compares App Store nutrition label claims against the privacy policy text.",
      "Flags mismatches such as hidden tracking, undisclosed SDKs, or missing opt-outs.",
      "Higher scores mean fewer critical inconsistencies were found.",
    ],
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
      "Cross-referenced declared SDKs and tracking domains against Exodus and DuckDuckGo tracker lists.",
      "High-risk categories include advertising, profiling, and device fingerprinting.",
      "Trackers not listed on the App Store label are flagged as discrepancies.",
    ],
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
        label: "All SDK matches",
        value:
          profile.sdkMatches.length > 0
            ? profile.sdkMatches.map((s) => s.sdkName ?? "Unknown").join(", ")
            : "No SDK matches",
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
      "Derived from NLP analysis of the developer's published privacy policy.",
      "Includes phrases about selling personal information, data brokers, or monetization.",
      "Selling data not reflected on the App Store label is flagged as a critical issue.",
    ],
    details: [
      { label: "Policy states sale", value: score.sellsData ? "Yes" : "No" },
      {
        label: "Retention period",
        value: signals?.retentionPeriod ?? "Not stated",
      },
      {
        label: "Do-not-sell opt-out",
        value: signals?.hasOptOut ? "Available" : "Not found or not stated",
      },
      {
        label: "Related red flags",
        value:
          signals?.redFlags && signals.redFlags.length > 0
            ? signals.redFlags.join("; ")
            : "None",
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
