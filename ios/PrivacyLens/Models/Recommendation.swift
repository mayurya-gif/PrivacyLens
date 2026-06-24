import Foundation

struct AppRecommendation: Codable, Identifiable {
    let actionType: String
    let title: String
    let description: String
    let settingsKey: String?
    let alternativeApp: AlternativeApp?
    let priority: Int

    var id: Int { priority }
}

struct AlternativeApp: Codable {
    let name: String
    let bundleId: String
    let reason: String
}
