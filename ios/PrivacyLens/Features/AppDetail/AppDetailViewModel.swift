import Foundation
import Observation

@Observable
final class AppDetailViewModel {
    let app: AppProfile
    var riskScore: RiskScore?
    var policySignals: PolicySignals?
    var sdkMatches: [SdkMatch] = []
    var dataTypes: [DataTypeItem] = []
    var criticalFlags: [Discrepancy] = []
    var discrepancies: [Discrepancy] = []
    var scoreHistory: [RiskScoreHistoryEntry] = []
    var isLoading = false
    var errorMessage: String?

    init(app: AppProfile) {
        self.app = app
        self.riskScore = app.riskScore
        self.policySignals = app.policySignals
        self.sdkMatches = app.sdkMatches ?? []
        self.dataTypes = app.dataTypes ?? []
        self.criticalFlags = (app.discrepancies ?? []).filter { $0.severity == "critical" }
        self.discrepancies = app.discrepancies ?? []
    }

    func load() async {
        guard riskScore == nil else {
            await loadScoreHistory()
            return
        }
        isLoading = true
        errorMessage = nil
        defer { isLoading = false }
        do {
            let profile = try await APIClient.shared.getAppProfile(bundleId: app.bundleId)
            apply(profile)
            if profile.riskScore == nil && profile.analysisStatus != "complete" {
                let analyzed = try await APIClient.shared.analyzeApp(bundleId: app.bundleId)
                apply(analyzed)
            }
            await loadScoreHistory()
        } catch {
            errorMessage = (error as? LocalizedError)?.errorDescription ?? "Could not load privacy profile."
        }
    }

    private func loadScoreHistory() async {
        do {
            scoreHistory = try await APIClient.shared.getScoreHistory(bundleId: app.bundleId)
        } catch {
            scoreHistory = []
        }
    }

    private func apply(_ profile: AppProfile) {
        riskScore = profile.riskScore
        policySignals = profile.policySignals
        sdkMatches = profile.sdkMatches ?? []
        dataTypes = profile.dataTypes ?? []
        criticalFlags = (profile.discrepancies ?? []).filter { $0.severity == "critical" }
        discrepancies = profile.discrepancies ?? []
    }
}
