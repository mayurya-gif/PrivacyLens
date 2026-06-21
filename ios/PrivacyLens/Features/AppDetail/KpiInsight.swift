import Foundation

enum KpiKind: String, Identifiable {
    case dataCollected = "data_collected"
    case sharing
    case transparency
    case highRiskTrackers = "high_risk_trackers"
    case sellsData = "sells_data"

    var id: String { rawValue }
}

struct KpiDetail: Identifiable {
    let label: String
    let value: String
    var id: String { label }
}

struct KpiInsight: Identifiable {
    let kind: KpiKind
    let title: String
    let summary: String
    let bullets: [String]
    let details: [KpiDetail]

    var id: String { kind.rawValue }
}

enum KpiInsightBuilder {
    static func build(
        score: RiskScore,
        policySignals: PolicySignals?,
        sdkMatches: [SdkMatch],
        discrepancies: [Discrepancy],
        dataTypes: [DataTypeItem]
    ) -> [KpiKind: KpiInsight] {
        let signals = policySignals
        let highRisk = sdkMatches.filter { $0.riskLevel == "high" }
        let linkedTypes = dataTypes.filter(\.linked)
        let critical = discrepancies.filter { $0.severity == "critical" }

        return [
            .dataCollected: KpiInsight(
                kind: .dataCollected,
                title: "Data collected",
                summary: collectionSummary(score.collectionScore),
                bullets: [
                    "Based on the App Store Privacy Nutrition Label.",
                    "Higher scores mean fewer sensitive data types are collected or linked to you.",
                    "Linked data can be tied to your identity across apps and websites."
                ],
                details: [
                    KpiDetail(label: "Score", value: pct(score.collectionScore)),
                    KpiDetail(
                        label: "Data types disclosed",
                        value: dataTypes.isEmpty
                            ? "None listed on App Store label"
                            : dataTypes.map(\.name).joined(separator: ", ")
                    ),
                    KpiDetail(
                        label: "Linked to identity",
                        value: linkedTypes.isEmpty
                            ? "None declared as linked"
                            : linkedTypes.map(\.name).joined(separator: ", ")
                    )
                ]
            ),
            .sharing: KpiInsight(
                kind: .sharing,
                title: "Sharing",
                summary: sharingSummary(score.sharingScore),
                bullets: [
                    "Measures third-party sharing with ad networks and partners.",
                    "High-risk SDKs increase sharing risk.",
                    "International transfers also affect this score."
                ],
                details: [
                    KpiDetail(label: "Score", value: pct(score.sharingScore)),
                    KpiDetail(label: "Third-party SDKs detected", value: String(sdkMatches.count)),
                    KpiDetail(label: "High-risk trackers", value: String(score.highRiskSdks)),
                    KpiDetail(
                        label: "Named in policy",
                        value: (signals?.namedThirdParties?.isEmpty == false)
                            ? signals!.namedThirdParties!.joined(separator: ", ")
                            : "None identified"
                    ),
                    KpiDetail(
                        label: "International transfers",
                        value: signals?.transfersInternationally == true ? "Disclosed in policy" : "Not disclosed"
                    )
                ]
            ),
            .transparency: KpiInsight(
                kind: .transparency,
                title: "Transparency",
                summary: transparencySummary(score.consistencyScore),
                bullets: [
                    "Compares App Store label claims against the privacy policy.",
                    "Flags hidden tracking, undisclosed SDKs, or missing opt-outs.",
                    "Higher scores mean fewer critical inconsistencies."
                ],
                details: [
                    KpiDetail(label: "Score", value: pct(score.consistencyScore)),
                    KpiDetail(label: "Critical inconsistencies", value: String(critical.count)),
                    KpiDetail(
                        label: "Opt-out available",
                        value: signals?.hasOptOut == true ? "Yes — per policy" : "No — or not stated"
                    ),
                    KpiDetail(
                        label: "Issues found",
                        value: discrepancies.compactMap(\.description).isEmpty
                            ? "No discrepancies detected"
                            : discrepancies.compactMap(\.description).joined(separator: "; ")
                    )
                ]
            ),
            .highRiskTrackers: KpiInsight(
                kind: .highRiskTrackers,
                title: "High-risk trackers",
                summary: score.highRiskSdks == 0
                    ? "No high-risk advertising or fingerprinting SDKs were matched."
                    : "\(score.highRiskSdks) high-risk tracker\(score.highRiskSdks == 1 ? "" : "s") matched.",
                bullets: [
                    "Cross-referenced against Exodus and DuckDuckGo tracker lists.",
                    "High-risk categories include advertising, profiling, and fingerprinting.",
                    "Undeclared trackers are flagged as discrepancies."
                ],
                details: [
                    KpiDetail(label: "Count", value: String(score.highRiskSdks)),
                    KpiDetail(
                        label: "Matched trackers",
                        value: highRisk.isEmpty
                            ? "None detected"
                            : highRisk.map { "\($0.sdkName ?? "Unknown") (\($0.trackerCategory ?? "unknown"))" }
                                .joined(separator: ", ")
                    ),
                    KpiDetail(
                        label: "All SDK matches",
                        value: sdkMatches.isEmpty
                            ? "No SDK matches"
                            : sdkMatches.compactMap(\.sdkName).joined(separator: ", ")
                    )
                ]
            ),
            .sellsData: KpiInsight(
                kind: .sellsData,
                title: "Sells data",
                summary: score.sellsData
                    ? "The privacy policy discloses sale or monetization of personal data."
                    : "No explicit data sale language was found in the privacy policy.",
                bullets: [
                    "Derived from NLP analysis of the published privacy policy.",
                    "Includes selling personal information or data broker language.",
                    "Undisclosed sales reduce transparency score."
                ],
                details: [
                    KpiDetail(label: "Policy states sale", value: score.sellsData ? "Yes" : "No"),
                    KpiDetail(label: "Retention period", value: signals?.retentionPeriod ?? "Not stated"),
                    KpiDetail(
                        label: "Do-not-sell opt-out",
                        value: signals?.hasOptOut == true ? "Available" : "Not found or not stated"
                    ),
                    KpiDetail(
                        label: "Related red flags",
                        value: (signals?.redFlags?.isEmpty == false)
                            ? signals!.redFlags!.joined(separator: "; ")
                            : "None"
                    )
                ]
            )
        ]
    }

    private static func pct(_ score: Double) -> String {
        "\(Int(score * 100))%"
    }

    private static func collectionSummary(_ score: Double) -> String {
        if score >= 0.8 { return "This app collects relatively little personal data." }
        if score >= 0.5 { return "This app collects a moderate amount of personal data." }
        return "This app collects extensive personal data, including sensitive categories."
    }

    private static func sharingSummary(_ score: Double) -> String {
        if score >= 0.8 { return "Limited third-party sharing detected." }
        if score >= 0.5 { return "Some third-party sharing or ad-related data flows are present." }
        return "Significant third-party sharing, including high-risk trackers or data sales."
    }

    private static func transparencySummary(_ score: Double) -> String {
        if score >= 0.8 { return "App Store disclosures and privacy policy appear aligned." }
        if score >= 0.5 { return "Some gaps exist between what the app declares and its policy." }
        return "Major inconsistencies found between App Store label and privacy policy."
    }
}
