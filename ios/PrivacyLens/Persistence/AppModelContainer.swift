import Foundation
import SwiftData

enum AppModelContainer {
    static let shared: ModelContainer = {
        let schema = Schema([WatchedApp.self, GradeAlert.self])
        let storeURL = applicationSupportDirectory.appending(path: "PrivacyLens.store")
        let configuration = ModelConfiguration(url: storeURL)

        do {
            return try ModelContainer(for: schema, configurations: configuration)
        } catch {
            fatalError("Could not create SwiftData store: \(error)")
        }
    }()

    /// Ensures `Library/Application Support` exists before SwiftData opens the store.
    /// Avoids noisy CoreData "Failed to stat path … default.store" logs on first launch.
    private static var applicationSupportDirectory: URL {
        let url = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first!
        do {
            try FileManager.default.createDirectory(at: url, withIntermediateDirectories: true)
        } catch {
            fatalError("Could not create Application Support directory: \(error)")
        }
        return url
    }
}
