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
    let calculation: KpiScoreBreakdown?
    let informationalSdkList: InformationalSdkList?

    var id: String { kind.rawValue }
}

struct InformationalSdkList {
    let title: String
    let items: [String]
    let footnote: String?
}

enum KpiInsightBuilder {
    static func build(
        score: RiskScore,
        policySignals: PolicySignals?,
        sdkMatches: [SdkMatch],
        analyticsSdks: [SdkMatch],
        discrepancies: [Discrepancy],
        dataTypes: [DataTypeItem],
        scoreBreakdown: ScoreBreakdown?
    ) -> [KpiKind: KpiInsight] {
        let signals = policySignals
        let highRisk = sdkMatches.filter { $0.riskLevel == "high" }
        let linkedTypes = dataTypes.filter(\.linked)
        let critical = discrepancies.filter { $0.severity == "critical" }
        let analyticsList = analyticsSdks.map(formatAnalyticsSdk)

        return [
            .dataCollected: KpiInsight(
                kind: .dataCollected,
                title: "Data collected",
                summary: collectionSummary(score.collectionScore),
                bullets: [
                    "Each sensitive App Store data type adds risk points (up to 40 total).",
                    "Cross-app tracking adds 15 risk points when declared.",
                    "Higher percentages mean fewer sensitive types and less tracking."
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
                ],
                calculation: scoreBreakdown?.collection,
                informationalSdkList: nil
            ),
            .sharing: KpiInsight(
                kind: .sharing,
                title: "Shared with others",
                summary: sharingSummary(score.sharingScore),
                bullets: [
                    "Data sale disclosures, high-risk SDKs, and international transfers add risk points.",
                    "Maximum sharing risk is capped at 40 points before converting to a percentage.",
                    "Analytics SDKs collect usage data but carry no threat penalty — listed below for transparency.",
                    "Higher percentages mean less third-party sharing exposure."
                ],
                details: [
                    KpiDetail(label: "Score", value: pct(score.sharingScore)),
                    KpiDetail(label: "Third-party SDKs detected", value: String(sdkMatches.count)),
                    KpiDetail(label: "High-risk trackers", value: String(score.highRiskSdks)),
                    KpiDetail(
                        label: "Analytics SDKs",
                        value: analyticsList.isEmpty
                            ? "None detected"
                            : "\(analyticsList.count) detected (informational only)"
                    ),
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
                ],
                calculation: scoreBreakdown?.sharing,
                informationalSdkList: analyticsList.isEmpty ? nil : InformationalSdkList(
                    title: "Analytics SDKs (not scored as threats)",
                    items: analyticsList,
                    footnote: "These tools measure app usage and performance. They are listed for transparency and do not reduce the sharing score."
                )
            ),
            .transparency: KpiInsight(
                kind: .transparency,
                title: "Transparency",
                summary: transparencySummary(score.consistencyScore),
                bullets: [
                    "Each critical label/policy mismatch adds 8 risk points (max 16).",
                    "Missing opt-out language adds 4 risk points.",
                    "Maximum transparency risk is capped at 20 points before converting to a percentage."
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
                ],
                calculation: scoreBreakdown?.transparency,
                informationalSdkList: nil
            ),
            .highRiskTrackers: KpiInsight(
                kind: .highRiskTrackers,
                title: "High-risk trackers",
                summary: score.highRiskSdks == 0
                    ? "No high-risk advertising or fingerprinting SDKs were matched."
                    : "\(score.highRiskSdks) high-risk tracker\(score.highRiskSdks == 1 ? "" : "s") matched.",
                bullets: [
                    "Count of SDKs classified as high-risk (advertising, profiling, fingerprinting).",
                    "Each high-risk tracker adds 5 risk points toward the Sharing score (max 15).",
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
                        label: "Sharing impact",
                        value: "\(min(score.highRiskSdks * 5, 15)) / 15 risk pts"
                    )
                ],
                calculation: highRiskCalculation(scoreBreakdown: scoreBreakdown, score: score),
                informationalSdkList: nil
            ),
            .sellsData: KpiInsight(
                kind: .sellsData,
                title: "Sells data",
                summary: score.sellsData
                    ? "The privacy policy discloses sale or monetization of personal data."
                    : "No explicit data sale language was found in the privacy policy.",
                bullets: [
                    "Boolean signal from privacy policy NLP analysis.",
                    "When true, adds 20 risk points toward the Sharing score.",
                    "Undisclosed sales also trigger critical transparency flags."
                ],
                details: [
                    KpiDetail(label: "Policy states sale", value: score.sellsData ? "Yes" : "No"),
                    KpiDetail(
                        label: "Sharing impact",
                        value: score.sellsData ? "20 / 20 risk pts" : "0 / 20 risk pts"
                    ),
                    KpiDetail(label: "Retention period", value: signals?.retentionPeriod ?? "Not stated"),
                    KpiDetail(
                        label: "Do-not-sell opt-out",
                        value: signals?.hasOptOut == true ? "Available" : "Not found or not stated"
                    )
                ],
                calculation: sellsDataCalculation(scoreBreakdown: scoreBreakdown, score: score),
                informationalSdkList: nil
            )
        ]
    }

    private static func formatAnalyticsSdk(_ sdk: SdkMatch) -> String {
        let name = sdk.sdkName ?? sdk.dataSharedWith ?? "Unknown"
        if let shared = sdk.dataSharedWith, shared != sdk.sdkName {
            return "\(name) (data to \(shared))"
        }
        return name
    }

    private static func highRiskCalculation(
        scoreBreakdown: ScoreBreakdown?,
        score: RiskScore
    ) -> KpiScoreBreakdown? {
        guard let sharing = scoreBreakdown?.sharing else { return nil }
        let lines = sharing.lines.filter { $0.label.localizedCaseInsensitiveContains("high-risk") }
        let points = lines.reduce(0) { $0 + $1.points }
        return KpiScoreBreakdown(
            riskPoints: points,
            maxRiskPoints: 15,
            score: score.sharingScore,
            scorePercent: Int(score.sharingScore * 100),
            formula: "Each high-risk tracker adds 5 risk points to Sharing (max 15 pts).",
            lines: lines.isEmpty
                ? [ScoreBreakdownLine(label: "No high-risk tracker penalty applied", points: 0)]
                : lines
        )
    }

    private static func sellsDataCalculation(
        scoreBreakdown: ScoreBreakdown?,
        score: RiskScore
    ) -> KpiScoreBreakdown? {
        guard let sharing = scoreBreakdown?.sharing else { return nil }
        let lines = sharing.lines.filter { $0.label.localizedCaseInsensitiveContains("data sale") }
        let points = lines.reduce(0) { $0 + $1.points }
        return KpiScoreBreakdown(
            riskPoints: points,
            maxRiskPoints: 20,
            score: score.sharingScore,
            scorePercent: Int(score.sharingScore * 100),
            formula: "Data sale disclosure adds 20 risk points to the Sharing score.",
            lines: lines.isEmpty
                ? [ScoreBreakdownLine(label: "No data sale penalty applied", points: 0)]
                : lines
        )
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
