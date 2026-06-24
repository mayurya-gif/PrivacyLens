import Foundation

struct AppProfile: Codable, Identifiable, Hashable {
    var id: String { bundleId }
    let bundleId: String
    let appName: String
    let developerName: String?
    let appStoreUrl: String?
    let iconUrl: String?
    let category: String?
    let privacyPolicyUrl: String?
    let lastAnalyzedAt: Date?
    let riskScore: RiskScore?
    let policySignals: PolicySignals?
    let sdkMatches: [SdkMatch]?
    let analyticsSdks: [SdkMatch]?
    let discrepancies: [Discrepancy]?
    let dataTypes: [DataTypeItem]?
    let scoreBreakdown: ScoreBreakdown?
    let analysisStatus: String?
    let jobId: String?
}

struct AnalysisStatus: Codable {
    let bundleId: String
    let jobId: String?
    let status: String
    let error: String?
}

struct AppSearchResult: Codable, Identifiable, Hashable {
    var id: String { bundleId }
    let bundleId: String
    let appName: String
    let developerName: String?
    let iconUrl: String?
    let category: String?
}

struct RiskScore: Codable, Hashable {
    let overallGrade: String
    let overallScore: Double
    let collectionScore: Double
    let sharingScore: Double
    let consistencyScore: Double
    let highRiskSdks: Int
    let sellsData: Bool
    let verdict: String?
    let criticalCount: Int?
    let highCount: Int?
    let mediumCount: Int?
    let infoCount: Int?
    let firedSignals: [String]?
    let modelVersion: String?
    let computedGrade: String?
    let overrideReason: String?
    let computedAt: String?
}

extension RiskScore {
    var wasOverridden: Bool {
        computedGrade != nil && computedGrade != overallGrade
    }

    var overrideDescription: String? {
        guard wasOverridden, let reason = overrideReason else { return nil }
        return reason.components(separatedBy: ".").first?
            .trimmingCharacters(in: .whitespaces)
    }
}

struct ScoreBreakdownLine: Codable, Hashable, Identifiable {
    var id: String { label }
    let label: String
    let points: Double
}

struct KpiScoreBreakdown: Codable, Hashable {
    let riskPoints: Double
    let maxRiskPoints: Double
    let score: Double
    let scorePercent: Int
    let formula: String
    let lines: [ScoreBreakdownLine]
}

struct ScoreBreakdown: Codable, Hashable {
    let collection: KpiScoreBreakdown
    let sharing: KpiScoreBreakdown
    let transparency: KpiScoreBreakdown
}

struct PolicySignals: Codable, Hashable {
    let sellsData: Bool?
    let namedThirdParties: [String]?
    let retentionPeriod: String?
    let hasOptOut: Bool?
    let transfersInternationally: Bool?
    let redFlags: [String]?
}

struct SdkMatch: Codable, Hashable, Identifiable {
    var id: String { sdkName ?? UUID().uuidString }
    let sdkName: String?
    let trackerCategory: String?
    let riskLevel: String?
    let dataSharedWith: String?
}

struct Discrepancy: Codable, Hashable, Identifiable {
    var id: String { description ?? UUID().uuidString }
    let flagType: String?
    let description: String?
    let severity: String?
}

struct DataTypeItem: Codable, Hashable, Identifiable {
    var id: String { name }
    let name: String
    let linked: Bool
}
