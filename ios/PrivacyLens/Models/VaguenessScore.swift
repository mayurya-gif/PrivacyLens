import Foundation
import SwiftUI

struct VaguenessScore: Codable {
    let overallScore: Double
    let grade: String
    let gradeLetter: String
    let modalityDensity: Double?
    let conditionDensity: Double?
    let generalizationDensity: Double?
    let quantifierDensity: Double?
    let reassuranceCount: Int?
    let specificityScore: Double?
    let fleschKincaidGrade: Double?
    let wordCount: Int?
    let sentenceCount: Int?
    let flaggedSentences: [FlaggedSentence]

    var displayGrade: String { gradeLetter }

    var gradeColor: Color {
        switch gradeLetter {
        case "A": return Color(hex: "#34C759")
        case "B": return Color(hex: "#30D158")
        case "C": return Color(hex: "#FF9500")
        case "D": return Color(hex: "#FF6B00")
        default:  return Color(hex: "#FF3B30")
        }
    }

    var plainEnglishGrade: String {
        switch grade {
        case "clear":           return "Clear and specific"
        case "mixed":           return "Mixed — some vague language"
        case "vague":           return "Vague — hard to rely on"
        case "very_vague":      return "Very vague — minimal commitments"
        default:                return "Extremely vague — no real commitments"
        }
    }

    var readingLevelDescription: String {
        let g = fleschKincaidGrade ?? 0
        switch g {
        case ..<9:   return "Easy to read (Grade \(Int(g)))"
        case 9..<13: return "High school level (Grade \(Int(g)))"
        case 13..<16: return "College level (Grade \(Int(g)))"
        default:     return "Graduate level (Grade \(Int(g))) — very hard to read"
        }
    }
}

struct FlaggedSentence: Codable, Identifiable {
    let text: String
    let score: Double
    let isHighStakes: Bool
    let explanation: String?

    var id: String { text }

    var scoreColor: Color {
        score >= 60 ? Color(hex: "#FF9500") : Color(hex: "#FF3B30")
    }
}
