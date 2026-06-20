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

    static func appProfile(bundleId: String) -> URL {
        baseURL.appendingPathComponent("apps/\(bundleId)")
    }
}
