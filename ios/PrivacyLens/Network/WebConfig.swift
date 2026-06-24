import Foundation

enum WebConfig {
    private static let userDefaultsKey = "privacylens.webBaseURL"

    /// Base URL for the PrivacyLens web dashboard (methodology, signals, dispute pages).
    static var baseURL: URL {
        if let env = ProcessInfo.processInfo.environment["PRIVACYLENS_WEB_BASE_URL"],
           !env.isEmpty,
           let url = URL(string: env) {
            return url
        }
        if let saved = UserDefaults.standard.string(forKey: userDefaultsKey),
           !saved.isEmpty,
           let url = URL(string: saved) {
            return url
        }
        return derivedFromAPIBase
    }

    /// Same host as the API, port 3000 — matches `npm run dev` when API is on :8000.
    private static var derivedFromAPIBase: URL {
        let api = APIConfig.baseURL
        guard var components = URLComponents(url: api, resolvingAgainstBaseURL: false) else {
            return URL(string: "http://localhost:3000")!
        }
        components.port = 3000
        components.path = ""
        components.query = nil
        components.fragment = nil
        return components.url ?? URL(string: "http://localhost:3000")!
    }

    static func methodologyURL(fragment: String? = nil) -> URL {
        var components = URLComponents(
            url: baseURL.appendingPathComponent("methodology"),
            resolvingAgainstBaseURL: false
        )!
        if let fragment, !fragment.isEmpty {
            components.fragment = fragment
        }
        return components.url ?? baseURL.appendingPathComponent("methodology")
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
}
