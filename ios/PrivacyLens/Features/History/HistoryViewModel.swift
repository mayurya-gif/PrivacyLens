import Foundation
import Observation

@Observable
final class HistoryViewModel {
    var apps: [AnalyzedAppSummary] = []
    var total = 0
    var isLoading = false
    var errorMessage: String?
    var reanalyzingBundleId: String?

    func load() async {
        isLoading = true
        errorMessage = nil
        defer { isLoading = false }
        do {
            let list = try await APIClient.shared.listAnalyzedApps()
            apps = list.apps
            total = list.total
        } catch {
            errorMessage = (error as? LocalizedError)?.errorDescription ?? "Could not load history."
            apps = []
            total = 0
        }
    }

    func reanalyze(bundleId: String) async {
        reanalyzingBundleId = bundleId
        defer { reanalyzingBundleId = nil }
        do {
            _ = try await APIClient.shared.reanalyzeApp(bundleId: bundleId)
            await load()
        } catch {
            errorMessage = (error as? LocalizedError)?.errorDescription ?? "Re-analysis failed."
        }
    }
}
