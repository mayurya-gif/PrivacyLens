import SwiftUI

enum DS {
    static let pagePadding: CGFloat = 20
    static let cardPadding: CGFloat = 16
    static let cardRadius: CGFloat = 16
    static let cardSpacing: CGFloat = 12
    static let sectionSpacing: CGFloat = 28

    static func gradeColor(_ grade: String) -> Color {
        switch grade {
        case "A": return Color(hex: "#34C759")
        case "B": return Color(hex: "#30D158")
        case "C": return Color(hex: "#FF9500")
        case "D": return Color(hex: "#FF6B00")
        default:  return Color(hex: "#FF3B30")
        }
    }

    static let collectionColor  = Color(hex: "#FF375F")
    static let sharingColor     = Color(hex: "#FF9F0A")
    static let consistencyColor = Color(hex: "#30D158")

    static let gradeFont = Font.system(size: 72, weight: .bold, design: .default)
    static let heroFont  = Font.system(size: 28, weight: .bold, design: .rounded)
    static let titleFont = Font.system(size: 17, weight: .semibold)
    static let bodyFont  = Font.system(size: 15, weight: .regular)
    static let captionFont = Font.system(size: 13, weight: .regular)
    static let monoFont  = Font.system(size: 12, weight: .regular, design: .monospaced)
}

extension Color {
    init(hex: String) {
        let hex = hex.trimmingCharacters(in: CharacterSet.alphanumerics.inverted)
        var int: UInt64 = 0
        Scanner(string: hex).scanHexInt64(&int)
        let r = Double((int >> 16) & 0xFF) / 255
        let g = Double((int >> 8) & 0xFF) / 255
        let b = Double(int & 0xFF) / 255
        self.init(red: r, green: g, blue: b)
    }
}
