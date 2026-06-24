import Foundation

enum Endpoints {
    static var baseURL: URL { APIConfig.baseURL }

    static func search(query: String) -> URL {
        var components = URLComponents(url: baseURL.appendingPathComponent("search"), resolvingAgainstBaseURL: true)!
        components.queryItems = [URLQueryItem(name: "q", value: query)]
        return components.url!
    }

    static func analyze() -> URL {
        baseURL.appendingPathComponent("apps/analyze")
    }

    static func analyzedApps(limit: Int = 50, offset: Int = 0) -> URL {
        var components = URLComponents(url: baseURL.appendingPathComponent("apps"), resolvingAgainstBaseURL: true)!
        components.queryItems = [
            URLQueryItem(name: "limit", value: String(limit)),
            URLQueryItem(name: "offset", value: String(offset)),
        ]
        return components.url!
    }

    static func reanalyze(bundleId: String) -> URL {
        baseURL.appendingPathComponent("apps/\(bundleId)/reanalyze")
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

    static func archivedGrade(bundleId: String) -> URL {
        baseURL.appendingPathComponent("apps/\(bundleId)/archived-grade")
    }

    static func vaguenessScore(bundleId: String) -> URL {
        baseURL.appendingPathComponent("apps/\(bundleId)/vagueness")
    }

    static func scoreBreakdown(bundleId: String) -> URL {
        baseURL.appendingPathComponent("apps/\(bundleId)/score-breakdown")
    }

    static func evidenceTrail(bundleId: String) -> URL {
        baseURL.appendingPathComponent("apps/\(bundleId)/evidence-trail")
    }

    static func gradeDiff(bundleId: String) -> URL {
        baseURL.appendingPathComponent("apps/\(bundleId)/grade-diff")
    }

    static func registerDevice() -> URL {
        baseURL.appendingPathComponent("devices/register")
    }

    static func health() -> URL {
        baseURL.appendingPathComponent("health")
    }

    static func healthScore() -> URL {
        baseURL.appendingPathComponent("health-score")
    }

    static func breachResults(deviceToken: String) -> URL {
        var components = URLComponents(
            url: baseURL.appendingPathComponent("breaches/results"),
            resolvingAgainstBaseURL: true
        )!
        components.queryItems = [URLQueryItem(name: "deviceToken", value: deviceToken)]
        return components.url!
    }

    static func registerBreachEmail() -> URL {
        baseURL.appendingPathComponent("breaches/register-email")
    }

    static func recommendations(bundleId: String) -> URL {
        baseURL.appendingPathComponent("apps/\(bundleId)/recommendations")
    }

    static func familyScan(bundleId: String) -> URL {
        baseURL.appendingPathComponent("apps/\(bundleId)/family-scan")
    }

    static func rightsTypes() -> URL {
        baseURL.appendingPathComponent("rights/types")
    }

    static func rightsGenerate() -> URL {
        baseURL.appendingPathComponent("rights/generate")
    }

    static func removalStart() -> URL {
        baseURL.appendingPathComponent("apps/removal/start")
    }

    static func removalStatus(deviceToken: String) -> URL {
        var components = URLComponents(
            url: baseURL.appendingPathComponent("apps/removal/status"),
            resolvingAgainstBaseURL: true
        )!
        components.queryItems = [URLQueryItem(name: "deviceToken", value: deviceToken)]
        return components.url!
    }

    static func quantifyExposure() -> URL {
        baseURL.appendingPathComponent("exposure/quantify")
    }

    static func progressSummary(deviceToken: String) -> URL {
        var components = URLComponents(
            url: baseURL.appendingPathComponent("progress/summary"),
            resolvingAgainstBaseURL: true
        )!
        components.queryItems = [URLQueryItem(name: "device_token", value: deviceToken)]
        return components.url!
    }

    static func recordAction() -> URL {
        baseURL.appendingPathComponent("progress/record-action")
    }

    static func watchlistIds(deviceToken: String) -> URL {
        var components = URLComponents(
            url: baseURL.appendingPathComponent("watchlist/ids"),
            resolvingAgainstBaseURL: true
        )!
        components.queryItems = [URLQueryItem(name: "device_token", value: deviceToken)]
        return components.url!
    }
}
