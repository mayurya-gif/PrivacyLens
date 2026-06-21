import Foundation

enum Endpoints {
    static let baseURL = URL(string: ProcessInfo.processInfo.environment["PRIVACYLENS_API_BASE_URL"]
        ?? "http://localhost:8000")!

    static func search(query: String) -> URL {
        var components = URLComponents(url: baseURL.appendingPathComponent("search"), resolvingAgainstBaseURL: true)!
        components.queryItems = [URLQueryItem(name: "q", value: query)]
        return components.url!
    }

    static func analyze() -> URL {
        baseURL.appendingPathComponent("apps/analyze")
    }

    static func analysisStatus(bundleId: String) -> URL {
        baseURL.appendingPathComponent("apps/\(bundleId)/status")
    }

    static func scoreHistory(bundleId: String) -> URL {
        baseURL.appendingPathComponent("apps/\(bundleId)/scores/history")
    }

    static func appProfile(bundleId: String) -> URL {
        baseURL.appendingPathComponent("apps/\(bundleId)")
    }

    static func appSignals(bundleId: String) -> URL {
        baseURL.appendingPathComponent("apps/\(bundleId)/signals")
    }

    static func appChanges(bundleId: String) -> URL {
        baseURL.appendingPathComponent("apps/\(bundleId)/changes")
    }

    static func appPeers(bundleId: String) -> URL {
        baseURL.appendingPathComponent("apps/\(bundleId)/peers")
    }

    static func registerDevice() -> URL {
        baseURL.appendingPathComponent("devices/register")
    }
}
