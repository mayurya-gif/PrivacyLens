import Foundation

enum APIError: Error, LocalizedError {
    case invalidURL
    case httpError(Int)
    case decodingError
    case analysisFailed(String)
    case timedOut

    var errorDescription: String? {
        switch self {
        case .invalidURL:
            return "Invalid URL"
        case .httpError(let code):
            return "Server error (\(code))"
        case .decodingError:
            return "Could not read server response"
        case .analysisFailed(let message):
            return message
        case .timedOut:
            return "Analysis is taking longer than expected. Please try again."
        }
    }
}

private struct APIErrorBody: Decodable {
    let error: String?
    let message: String?
}

actor APIClient {
    static let shared = APIClient()
    private let session = URLSession.shared
    private let decoder: JSONDecoder = {
        let d = JSONDecoder()
        d.keyDecodingStrategy = .useDefaultKeys
        d.dateDecodingStrategy = .iso8601
        return d
    }()

    func searchApps(query: String) async throws -> [AppSearchResult] {
        try await get(url: Endpoints.search(query: query))
    }

    func analyzeApp(bundleId: String) async throws -> AppProfile {
        struct Body: Encodable { let bundleId: String }
        let initial: AppProfile = try await post(url: Endpoints.analyze(), body: Body(bundleId: bundleId))
        if initial.analysisStatus == "complete" {
            return initial
        }
        return try await pollUntilComplete(bundleId: bundleId)
    }

    func pollUntilComplete(bundleId: String, maxAttempts: Int = 30) async throws -> AppProfile {
        for _ in 0..<maxAttempts {
            try await Task.sleep(for: .seconds(2))

            if let status = try? await getAnalysisStatus(bundleId: bundleId),
               status.status == "failed" {
                throw APIError.analysisFailed(status.error ?? "Analysis failed. Please try again.")
            }

            let profile = try await getAppProfile(bundleId: bundleId)
            if profile.analysisStatus == "complete" {
                return profile
            }
            if profile.analysisStatus == "failed" {
                throw APIError.analysisFailed("Analysis failed. Please try again.")
            }
        }
        throw APIError.timedOut
    }

    func getAnalysisStatus(bundleId: String) async throws -> AnalysisStatus {
        try await get(url: Endpoints.analysisStatus(bundleId: bundleId))
    }

    func getScoreHistory(bundleId: String) async throws -> [RiskScoreHistoryEntry] {
        try await get(url: Endpoints.scoreHistory(bundleId: bundleId))
    }

    func getAppProfile(bundleId: String) async throws -> AppProfile {
        try await get(url: Endpoints.appProfile(bundleId: bundleId))
    }

    func getSignals(bundleId: String) async throws -> SignalGroup {
        try await get(url: Endpoints.appSignals(bundleId: bundleId))
    }

    func getChanges(bundleId: String) async throws -> [PolicyChange] {
        try await get(url: Endpoints.appChanges(bundleId: bundleId))
    }

    func getPeers(bundleId: String) async throws -> PeerComparison {
        try await get(url: Endpoints.appPeers(bundleId: bundleId))
    }

    func registerDeviceToken(_ token: String) async throws {
        struct Body: Encodable { let token: String }
        struct EmptyResponse: Decodable {}
        let _: EmptyResponse = try await post(url: Endpoints.registerDevice(), body: Body(token: token))
    }

    private func get<T: Decodable>(url: URL) async throws -> T {
        let (data, response) = try await session.data(from: url)
        guard let http = response as? HTTPURLResponse else { throw APIError.invalidURL }
        guard (200...299).contains(http.statusCode) else {
            throw parseHTTPError(statusCode: http.statusCode, data: data)
        }
        do {
            return try decoder.decode(T.self, from: data)
        } catch {
            throw APIError.decodingError
        }
    }

    private func post<T: Decodable, B: Encodable>(url: URL, body: B) async throws -> T {
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try JSONEncoder().encode(body)
        let (data, response) = try await session.data(for: request)
        guard let http = response as? HTTPURLResponse else { throw APIError.invalidURL }
        guard (200...299).contains(http.statusCode) else {
            throw parseHTTPError(statusCode: http.statusCode, data: data)
        }
        do {
            return try decoder.decode(T.self, from: data)
        } catch {
            throw APIError.decodingError
        }
    }

    private func parseHTTPError(statusCode: Int, data: Data) -> APIError {
        if let body = try? decoder.decode(APIErrorBody.self, from: data),
           let message = body.message, !message.isEmpty {
            if body.error == "not_found" {
                return .analysisFailed(message)
            }
            return .httpError(statusCode)
        }
        return .httpError(statusCode)
    }
}
