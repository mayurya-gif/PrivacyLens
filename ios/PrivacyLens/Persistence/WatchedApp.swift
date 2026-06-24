import SwiftData
import Foundation

@Model
final class WatchedApp {
    @Attribute(.unique) var bundleId: String
    var appName: String
    var developerName: String?
    var iconUrl: String?
    var addedAt: Date
    var lastKnownGrade: String?
    var seenModelVersion: String?

    init(bundleId: String, appName: String, developerName: String? = nil, iconUrl: String? = nil, lastKnownGrade: String? = nil, seenModelVersion: String? = nil) {
        self.bundleId = bundleId
        self.appName = appName
        self.developerName = developerName
        self.iconUrl = iconUrl
        self.addedAt = .now
        self.lastKnownGrade = lastKnownGrade
        self.seenModelVersion = seenModelVersion
    }
}
