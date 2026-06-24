import SwiftUI
import SwiftData
import UserNotifications

extension Notification.Name {
    static let openAppDetail = Notification.Name("privacylens.openAppDetail")
    static let openBreachMonitor = Notification.Name("privacylens.openBreachMonitor")
    static let openWeeklyDigest = Notification.Name("privacylens.openWeeklyDigest")
}

@main
struct PrivacyLensApp: App {
    @UIApplicationDelegateAdaptor(AppDelegate.self) var appDelegate
    @AppStorage("privacylens.onboardingComplete") private var onboardingComplete = false

    init() {
        migrateLegacyUserDefaultsKeys()
    }

    var body: some Scene {
        WindowGroup {
            if onboardingComplete {
                MainTabView()
                    .environment(AppEnvironment())
            } else {
                OnboardingView()
            }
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

    func userNotificationCenter(
        _: UNUserNotificationCenter,
        willPresent _: UNNotification,
        withCompletionHandler completionHandler: @escaping (UNNotificationPresentationOptions) -> Void
    ) {
        completionHandler([.banner, .sound])
    }

    func userNotificationCenter(
        _: UNUserNotificationCenter,
        didReceive response: UNNotificationResponse,
        withCompletionHandler completionHandler: @escaping () -> Void
    ) {
        let userInfo = response.notification.request.content.userInfo
        if let type = userInfo["type"] as? String {
            switch type {
            case "grade_change":
                if let bundleId = userInfo["bundle_id"] as? String {
                    NotificationCenter.default.post(name: .openAppDetail, object: bundleId)
                }
            case "breach_alert":
                NotificationCenter.default.post(name: .openBreachMonitor, object: nil)
            case "weekly_digest":
                NotificationCenter.default.post(name: .openWeeklyDigest, object: userInfo)
            default:
                break
            }
        }
        completionHandler()
    }
}
