import SwiftData
import Foundation

@Model
final class GradeAlert {
    @Attribute(.unique) var id: UUID
    var bundleId: String
    var appName: String
    var previousGrade: String
    var newGrade: String
    var detectedAt: Date

    init(
        bundleId: String,
        appName: String,
        previousGrade: String,
        newGrade: String,
        detectedAt: Date = .now
    ) {
        self.id = UUID()
        self.bundleId = bundleId
        self.appName = appName
        self.previousGrade = previousGrade
        self.newGrade = newGrade
        self.detectedAt = detectedAt
    }
}
