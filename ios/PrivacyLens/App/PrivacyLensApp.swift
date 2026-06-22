import SwiftUI
import SwiftData
import UserNotifications

@main
struct PrivacyLensApp: App {
    @UIApplicationDelegateAdaptor(AppDelegate.self) var appDelegate

    init() {
        migrateLegacyUserDefaultsKeys()
    }

    var body: some Scene {
        WindowGroup {
            MainTabView()
                .environment(AppEnvironment())
        }
        .modelContainer(AppModelContainer.shared)
    }

    /// One-time migration from the legacy Vigil UserDefaults namespace.
    private func migrateLegacyUserDefaultsKeys() {
        let defaults = UserDefaults.standard
        let migrations: [(old: String, new: String)] = [
            ("vigil.deviceToken", "privacylens.deviceToken"),
            ("vigil.isPremium", "privacylens.isPremium"),
            ("vigil.apiBaseURL", "privacylens.apiBaseURL"),
        ]
        for (old, new) in migrations {
            if let value = defaults.object(forKey: old) {
                defaults.set(value, forKey: new)
                defaults.removeObject(forKey: old)
            }
        }
    }
}

class AppDelegate: NSObject, UIApplicationDelegate, UNUserNotificationCenterDelegate {
    func application(
        _ application: UIApplication,
        didFinishLaunchingWithOptions _: [UIApplication.LaunchOptionsKey: Any]?
    ) -> Bool {
        UNUserNotificationCenter.current().delegate = self
        Task {
            let granted = try? await UNUserNotificationCenter.current()
                .requestAuthorization(options: [.alert, .sound, .badge])
            if granted == true {
                await MainActor.run {
                    application.registerForRemoteNotifications()
                }
            }
        }
        return true
    }

    func application(_: UIApplication, didRegisterForRemoteNotificationsWithDeviceToken token: Data) {
        let tokenString = token.map { String(format: "%02.2hhx", $0) }.joined()
        DeviceTokenStore.shared.save(tokenString)
        Task {
            try? await APIClient.shared.registerDeviceToken(tokenString)
        }
    }
}
