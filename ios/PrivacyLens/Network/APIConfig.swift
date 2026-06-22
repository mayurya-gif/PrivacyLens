import Foundation

enum APIConfig {
    private static let userDefaultsKey = "privacylens.apiBaseURL"

    static var baseURL: URL {
        if let env = ProcessInfo.processInfo.environment["PRIVACYLENS_API_BASE_URL"],
           !env.isEmpty,
           let url = URL(string: env) {
            return url
        }
        if let saved = UserDefaults.standard.string(forKey: userDefaultsKey),
           !saved.isEmpty,
           let url = URL(string: saved) {
            return url
        }
        #if targetEnvironment(simulator)
        return URL(string: "http://localhost:8000")!
        #else
        return URL(string: "http://localhost:8000")!
        #endif
    }

    /// True when running on a physical device but still targeting localhost (won't reach the Mac).
    static var isMisconfiguredForDevice: Bool {
        #if targetEnvironment(simulator)
        return false
        #else
        guard let host = baseURL.host()?.lowercased() else { return false }
        return host == "localhost" || host == "127.0.0.1" || host == "::1"
        #endif
    }

    static var savedOverride: String? {
        UserDefaults.standard.string(forKey: userDefaultsKey)
    }

    static func saveBaseURL(_ value: String) {
        let trimmed = value.trimmingCharacters(in: .whitespacesAndNewlines)
        if trimmed.isEmpty {
            UserDefaults.standard.removeObject(forKey: userDefaultsKey)
        } else {
            UserDefaults.standard.set(trimmed, forKey: userDefaultsKey)
        }
    }

    static var deviceSetupHint: String {
        "On iPhone, localhost is the phone itself. Run `npm run dev:api:device` on your Mac, then set Tools → Developer → API URL to http://YOUR_MAC_IP:8000"
    }
}
