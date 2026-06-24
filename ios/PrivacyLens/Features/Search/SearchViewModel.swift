import Foundation
import Observation

@MainActor
@Observable
final class SearchViewModel {
    var query = ""
    var results: [AppSearchResult] = []
    var isSearching = false
    var isAnalyzing = false
    var errorMessage: String?
    var analyzeError: String?
    var apiAvailable = true

    private var searchTask: Task<Void, Never>?

    func refreshAPIStatus() async {
        apiAvailable = await APIClient.shared.pingHealth()
        if !apiAvailable {
            errorMessage = APIError.serverUnavailable.errorDescription
        } else if errorMessage == APIError.serverUnavailable.errorDescription {
            errorMessage = nil
        }
    }

    func scheduleSearch(for text: String) {
        searchTask?.cancel()
        guard text.count >= 2 else {
            results = []
            if apiAvailable {
                errorMessage = nil
            }
            return
        }
        searchTask = Task {
            try? await Task.sleep(for: .milliseconds(350))
            guard !Task.isCancelled else { return }
            await search()
        }
    }

    func search() async {
        guard query.count >= 2 else { return }
        guard await ensureAPIAvailable() else { return }

        isSearching = true
        defer { isSearching = false }
        do {
            results = try await APIClient.shared.searchApps(query: query)
            errorMessage = nil
        } catch {
            errorMessage = (error as? LocalizedError)?.errorDescription ?? error.localizedDescription
            results = []
        }
    }

    func analyze(bundleId: String) async throws -> AppProfile {
        analyzeError = nil
        guard await ensureAPIAvailable() else {
            throw APIError.serverUnavailable
        }

        isAnalyzing = true
        defer { isAnalyzing = false }
        do {
            return try await APIClient.shared.analyzeApp(bundleId: bundleId)
        } catch {
            analyzeError = (error as? LocalizedError)?.errorDescription ?? error.localizedDescription
            throw error
        }
    }

    private func ensureAPIAvailable() async -> Bool {
        await refreshAPIStatus()
        return apiAvailable
    }
}
