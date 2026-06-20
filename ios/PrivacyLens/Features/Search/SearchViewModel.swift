import Foundation
import Observation

@Observable
final class SearchViewModel {
    var query = ""
    var results: [AppSearchResult] = []
    var isSearching = false
    var isAnalyzing = false
    var errorMessage: String?

    func search() async {
        guard query.count >= 2 else { return }
        isSearching = true
        defer { isSearching = false }
        do {
            results = try await APIClient.shared.searchApps(query: query)
            errorMessage = nil
        } catch {
            errorMessage = error.localizedDescription
            results = []
        }
    }

    func analyze(bundleId: String) async throws -> AppProfile {
        isAnalyzing = true
        defer { isAnalyzing = false }
        return try await APIClient.shared.analyzeApp(bundleId: bundleId)
    }
}
