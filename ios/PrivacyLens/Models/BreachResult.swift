import Foundation
import SwiftUI

struct BreachResult: Codable, Identifiable {
    let breachName: String
    let breachDate: String?
    let dataClasses: [String]
    let isSensitive: Bool
    let firstDetected: Date
    let emailMasked: String

    var id: String { breachName + emailMasked }

    var severityColor: Color {
        isSensitive ? Color(hex: "#FF3B30") : Color(hex: "#FF9500")
    }

    var displayDate: String {
        breachDate ?? "Date unknown"
    }
}

struct BreachSummary: Codable {
    let emailMasked: String
    let breachCount: Int
    let breaches: [BreachPreview]
}

struct BreachPreview: Codable {
    let breachName: String
    let breachDate: String?
    let dataClasses: [String]
    let isSensitive: Bool
}
