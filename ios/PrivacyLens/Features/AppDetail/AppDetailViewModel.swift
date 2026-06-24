import Foundation
import Observation
import SwiftData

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
    var shouldShowGradeChangedBanner = false
    var previousGrade: String?
    var scoreBreakdownDetail: ScoreBreakdownDetail?
    var evidenceItems: [EvidenceItem] = []
    var gradeDiff: GradeDiff?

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
                group.addTask { await self.loadScoreBreakdownDetail() }
                group.addTask { await self.loadEvidenceTrail() }
                group.addTask { await self.loadGradeDiff() }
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

    private func loadScoreBreakdownDetail() async {
        scoreBreakdownDetail = try? await APIClient.shared.getScoreBreakdown(
            bundleId: app.bundleId
        )
    }

    private func loadEvidenceTrail() async {
        let resp = try? await APIClient.shared.getEvidenceTrail(bundleId: app.bundleId)
        evidenceItems = resp?.evidenceTrail ?? []
    }

    private func loadGradeDiff() async {
        gradeDiff = try? await APIClient.shared.getGradeDiff(bundleId: app.bundleId)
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
                group.addTask { await self.loadScoreBreakdownDetail() }
                group.addTask { await self.loadEvidenceTrail() }
                group.addTask { await self.loadGradeDiff() }
            }
        } catch {
            errorMessage = (error as? LocalizedError)?.errorDescription ?? "Re-analysis failed."
        }
    }

    func checkGradeChange(modelContext: ModelContext) async {
        guard let score = riskScore, score.modelVersion == "v2.0" else { return }

        let bundleId = app.bundleId
        let descriptor = FetchDescriptor<WatchedApp>(
            predicate: #Predicate { $0.bundleId == bundleId }
        )
        guard let watched = try? modelContext.fetch(descriptor).first else { return }

        if watched.seenModelVersion == "v2.0" {
            return
        }

        previousGrade = try? await APIClient.shared.getArchivedGrade(bundleId: app.bundleId)
        if let prev = previousGrade, prev != score.overallGrade {
            shouldShowGradeChangedBanner = true
        } else if previousGrade == nil && watched.lastKnownGrade != nil && watched.lastKnownGrade != score.overallGrade {
            previousGrade = watched.lastKnownGrade
            shouldShowGradeChangedBanner = true
        }
    }

    func dismissGradeChangedBanner(modelContext: ModelContext) {
        shouldShowGradeChangedBanner = false
        let bundleId = app.bundleId
        let descriptor = FetchDescriptor<WatchedApp>(
            predicate: #Predicate { $0.bundleId == bundleId }
        )
        if let watched = try? modelContext.fetch(descriptor).first {
            watched.seenModelVersion = "v2.0"
            watched.lastKnownGrade = riskScore?.overallGrade
            try? modelContext.save()
        }
    }
}
