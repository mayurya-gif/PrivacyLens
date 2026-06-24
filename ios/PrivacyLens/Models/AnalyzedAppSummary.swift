import Foundation

struct AnalyzedAppSummary: Codable, Identifiable, Hashable {
    var id: String { bundleId }
    let bundleId: String
    let appName: String
    let developerName: String?
    let iconUrl: String?
    let category: String?
    let lastAnalyzedAt: Date?
    let overallGrade: String?
    let overallScore: Double?
    let analysisStatus: String
}

struct AnalyzedAppsList: Codable {
    let apps: [AnalyzedAppSummary]
    let total: Int
}
