import Foundation

struct HealthScore: Codable {
    let score: Int
    let grade: String
    let appsScanned: Int
    let criticalApps: Int
    let topRisk: String
    let improvementTip: String
    let collectionAvg: Double
    let sharingAvg: Double
    let consistencyAvg: Double
}
