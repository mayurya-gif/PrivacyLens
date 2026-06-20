import SwiftUI
import SwiftData

@main
struct PrivacyLensApp: App {
    var body: some Scene {
        WindowGroup {
            AppListView()
                .environment(AppEnvironment())
        }
        .modelContainer(for: WatchedApp.self)
    }
}
