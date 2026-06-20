import SwiftUI
import SwiftData

@main
struct PrivacyLensApp: App {
    var body: some Scene {
        WindowGroup {
            MainTabView()
                .environment(AppEnvironment())
        }
        .modelContainer(for: [WatchedApp.self, GradeAlert.self])
    }
}
