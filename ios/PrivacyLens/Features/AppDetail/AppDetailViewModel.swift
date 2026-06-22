import Foundation
import Observation

@MainActor
@Observable
final class AppDetailViewModel {
    let app: AppProfile
    var riskScore: RiskScore?
    var policySignals: PolicySignals?
    var sdkMatches: [SdkMatch] = []
    var analyticsSdks: [SdkMatch] = []
    var dataTypes: [DataTypeItem] = []
    var criticalFlags: [Discrepancy] = []
    var discrepancies: [Discrepancy] = []
    var scoreBreakdown: ScoreBreakdown?
    var scoreHistory: [RiskScoreHistoryEntry] = []
    var signalGroup: SignalGroup?
    var policyChanges: [PolicyChange] = []
    var peerComparison: PeerComparison?
    var vaguenessScore: VaguenessScore?
    var recommendations: [AppRecommendation] = []
    var familySignals: [FamilySafetySignal] = []
    var isLoading = false
    var isReanalyzing = false
    var errorMessage: String?

    init(app: AppProfile) {
        self.app = app
        self.riskScore = app.riskScore
        self.policySignals = app.policySignals
        self.sdkMatches = app.sdkMatches ?? []
        self.analyticsSdks = app.analyticsSdks ?? []
        self.dataTypes = app.dataTypes ?? []
        self.criticalFlags = (app.discrepancies ?? []).filter { $0.severity == "critical" }
        self.discrepancies = app.discrepancies ?? []
        self.scoreBreakdown = app.scoreBreakdown
    }

    func load() async {
        isLoading = riskScore == nil
        errorMessage = nil
        defer { isLoading = false }

        let apiOnline = await APIClient.shared.pingHealth()
        if !apiOnline {
            errorMessage = APIError.serverUnavailable.errorDescription
            if riskScore == nil {
                return
            }
        }

        do {
            if apiOnline {
                let profile = try await APIClient.shared.getAppProfile(bundleId: app.bundleId)
                apply(profile)
                if profile.riskScore == nil && profile.analysisStatus != "complete" {
                    let analyzed = try await APIClient.shared.analyzeApp(bundleId: app.bundleId)
                    apply(analyzed)
                }
            } else if riskScore == nil {
                return
            }

            guard apiOnline else { return }

            await withTaskGroup(of: Void.self) { group in
                group.addTask { await self.loadScoreHistory() }
                group.addTask { await self.loadSignals() }
                group.addTask { await self.loadChanges() }
                group.addTask { await self.loadPeers() }
                group.addTask { await self.loadVaguenessScore() }
                group.addTask { await self.loadRecommendations() }
            }
        } catch {
            errorMessage = (error as? LocalizedError)?.errorDescription ?? "Could not load privacy profile."
        }
    }

    func loadFamilySignals() async {
        familySignals = (try? await APIClient.shared.getFamilyScan(bundleId: app.bundleId)) ?? []
    }

    private func loadScoreHistory() async {
        do {
            scoreHistory = try await APIClient.shared.getScoreHistory(bundleId: app.bundleId)
        } catch {
            scoreHistory = []
        }
    }

    private func loadSignals() async {
        signalGroup = try? await APIClient.shared.getSignals(bundleId: app.bundleId)
    }

    private func loadChanges() async {
        policyChanges = (try? await APIClient.shared.getChanges(bundleId: app.bundleId)) ?? []
    }

    private func loadPeers() async {
        peerComparison = try? await APIClient.shared.getPeers(bundleId: app.bundleId)
    }

    private func loadVaguenessScore() async {
        vaguenessScore = try? await APIClient.shared.getVaguenessScore(bundleId: app.bundleId)
    }

    private func loadRecommendations() async {
        recommendations = (try? await APIClient.shared.getRecommendations(bundleId: app.bundleId)) ?? []
    }

    private func apply(_ profile: AppProfile) {
        riskScore = profile.riskScore
        policySignals = profile.policySignals
        sdkMatches = profile.sdkMatches ?? []
        analyticsSdks = profile.analyticsSdks ?? []
        dataTypes = profile.dataTypes ?? []
        criticalFlags = (profile.discrepancies ?? []).filter { $0.severity == "critical" }
        discrepancies = profile.discrepancies ?? []
        scoreBreakdown = profile.scoreBreakdown
    }

    func reanalyze() async {
        isReanalyzing = true
        errorMessage = nil
        defer { isReanalyzing = false }
        do {
            let profile = try await APIClient.shared.reanalyzeApp(bundleId: app.bundleId)
            apply(profile)
            await withTaskGroup(of: Void.self) { group in
                group.addTask { await self.loadScoreHistory() }
                group.addTask { await self.loadSignals() }
                group.addTask { await self.loadChanges() }
                group.addTask { await self.loadPeers() }
                group.addTask { await self.loadVaguenessScore() }
                group.addTask { await self.loadRecommendations() }
            }
        } catch {
            errorMessage = (error as? LocalizedError)?.errorDescription ?? "Re-analysis failed."
        }
    }
}
