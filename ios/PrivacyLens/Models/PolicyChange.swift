import Foundation

struct PolicyChange: Codable, Identifiable, Hashable {
    let id: Int
    let changeType: String
    let severity: String
    let description: String
    let oldValue: String?
    let newValue: String?
    let detectedAt: Date
}
