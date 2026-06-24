import Foundation

enum APIError: Error, LocalizedError {
    case invalidURL
    case httpError(Int)
    case decodingError
    case analysisFailed(String)
    case timedOut
    case serverUnavailable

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
        case .serverUnavailable:
            if APIConfig.isMisconfiguredForDevice {
                return APIConfig.deviceSetupHint
            }
            return "Could not connect to the PrivacyLens API. Start it with `npm run dev:api` (simulator) or `npm run dev:api:device` (iPhone), then relaunch."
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

    func reanalyzeApp(bundleId: String) async throws -> AppProfile {
        let initial: AppProfile = try await postEmpty(url: Endpoints.reanalyze(bundleId: bundleId))
        if initial.analysisStatus == "complete" {
            return initial
        }
        return try await pollUntilComplete(bundleId: bundleId)
    }

    func listAnalyzedApps(limit: Int = 50, offset: Int = 0) async throws -> AnalyzedAppsList {
        try await get(url: Endpoints.analyzedApps(limit: limit, offset: offset))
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

    func getVaguenessScore(bundleId: String) async throws -> VaguenessScore {
        try await get(url: Endpoints.vaguenessScore(bundleId: bundleId))
    }

    func getArchivedGrade(bundleId: String) async throws -> String? {
        struct GradeResponse: Decodable { let grade: String? }
        let resp: GradeResponse = try await get(url: Endpoints.archivedGrade(bundleId: bundleId))
        return resp.grade
    }

    func getScoreBreakdown(bundleId: String) async throws -> ScoreBreakdownDetail {
        try await get(url: Endpoints.scoreBreakdown(bundleId: bundleId))
    }

    func getEvidenceTrail(bundleId: String) async throws -> EvidenceTrailResponse {
        try await get(url: Endpoints.evidenceTrail(bundleId: bundleId))
    }

    func getGradeDiff(bundleId: String) async throws -> GradeDiff {
        try await get(url: Endpoints.gradeDiff(bundleId: bundleId))
    }

    func registerDeviceToken(_ token: String) async throws {
        struct Body: Encodable { let token: String }
        struct EmptyResponse: Decodable {}
        let _: EmptyResponse = try await post(url: Endpoints.registerDevice(), body: Body(token: token))
    }

    func getHealthScore(bundleIds: [String]) async throws -> HealthScore {
        try await post(url: Endpoints.healthScore(), body: bundleIds)
    }

    func registerEmailForBreaches(email: String, deviceToken: String) async throws -> BreachSummary {
        struct Body: Encodable {
            let email: String
            let deviceToken: String
        }
        return try await post(
            url: Endpoints.registerBreachEmail(),
            body: Body(email: email, deviceToken: deviceToken)
        )
    }

    func getBreachResults(deviceToken: String) async throws -> [BreachResult] {
        try await get(url: Endpoints.breachResults(deviceToken: deviceToken))
    }

    func getRecommendations(bundleId: String) async throws -> [AppRecommendation] {
        try await get(url: Endpoints.recommendations(bundleId: bundleId))
    }

    func getFamilyScan(bundleId: String) async throws -> [FamilySafetySignal] {
        try await get(url: Endpoints.familyScan(bundleId: bundleId))
    }

    func getRightsRequestTypes() async throws -> [RightsRequestType] {
        try await get(url: Endpoints.rightsTypes())
    }

    func generateRightsRequest(
        bundleId: String,
        requestType: String,
        userName: String,
        userEmail: String
    ) async throws -> RightsTemplate {
        struct Body: Encodable {
            let bundleId: String
            let requestType: String
            let userName: String
            let userEmail: String
        }
        return try await post(
            url: Endpoints.rightsGenerate(),
            body: Body(bundleId: bundleId, requestType: requestType, userName: userName, userEmail: userEmail)
        )
    }

    func startDataRemoval(
        deviceToken: String,
        firstName: String,
        lastName: String,
        city: String,
        state: String,
        birthYear: Int
    ) async throws -> RemovalStatus {
        struct Body: Encodable {
            let deviceToken: String
            let firstName: String
            let lastName: String
            let city: String
            let state: String
            let birthYear: Int
        }
        return try await post(
            url: Endpoints.removalStart(),
            body: Body(
                deviceToken: deviceToken,
                firstName: firstName,
                lastName: lastName,
                city: city,
                state: state,
                birthYear: birthYear
            )
        )
    }

    func getRemovalStatus(deviceToken: String) async throws -> RemovalStatus {
        try await get(url: Endpoints.removalStatus(deviceToken: deviceToken))
    }

    func quantifyExposure(bundleIds: [String]) async throws -> DataExposure {
        try await post(url: Endpoints.quantifyExposure(), body: bundleIds)
    }

    func getProgressSummary(deviceToken: String) async throws -> PrivacyProgress {
        try await get(url: Endpoints.progressSummary(deviceToken: deviceToken))
    }

    func recordAction(
        deviceToken: String,
        actionType: String,
        bundleId: String? = nil,
        description: String? = nil
    ) async throws {
        struct Body: Encodable {
            let device_token: String
            let action_type: String
            let bundle_id: String
            let description: String
        }
        struct Empty: Decodable {}
        let _: Empty = try await post(
            url: Endpoints.recordAction(),
            body: Body(
                device_token: deviceToken,
                action_type: actionType,
                bundle_id: bundleId ?? "",
                description: description ?? ""
            )
        )
    }

    func getWatchedBundleIds() async throws -> [String] {
        struct WatchlistResponse: Decodable { let bundleIds: [String] }
        let token = DeviceTokenStore.shared.token
        let resp: WatchlistResponse = try await get(url: Endpoints.watchlistIds(deviceToken: token))
        return resp.bundleIds
    }

    func pingHealth() async -> Bool {
        do {
            struct Health: Decodable { let status: String }
            let _: Health = try await get(url: Endpoints.health())
            return true
        } catch {
            return false
        }
    }

    private func get<T: Decodable>(url: URL) async throws -> T {
        let data: Data
        let response: URLResponse
        do {
            (data, response) = try await session.data(from: url)
        } catch {
            throw mapTransportError(error)
        }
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
        let data: Data
        let response: URLResponse
        do {
            (data, response) = try await session.data(for: request)
        } catch {
            throw mapTransportError(error)
        }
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

    private func postEmpty<T: Decodable>(url: URL) async throws -> T {
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        let data: Data
        let response: URLResponse
        do {
            (data, response) = try await session.data(for: request)
        } catch {
            throw mapTransportError(error)
        }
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

    private func mapTransportError(_ error: Error) -> APIError {
        if let urlError = error as? URLError {
            switch urlError.code {
            case .notConnectedToInternet,
                 .networkConnectionLost,
                 .cannotConnectToHost,
                 .cannotFindHost,
                 .timedOut,
                 .dnsLookupFailed:
                return .serverUnavailable
            default:
                break
            }
        }
        return .serverUnavailable
    }
}
