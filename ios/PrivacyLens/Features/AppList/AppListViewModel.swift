import Foundation
import Observation
import SwiftData

@Observable
final class AppListViewModel {
    var apps: [AppProfile] = []
    var healthScore: HealthScore?
    var dataExposure: DataExposure?
    var privacyProgress: PrivacyProgress?
    var isLoading = false
    var errorMessage: String?

    func loadProfiles(
        for watched: [WatchedApp],
        modelContext: ModelContext,
        isPremium: Bool
    ) async {
        isLoading = true
        errorMessage = nil
        defer { isLoading = false }

        guard !watched.isEmpty else {
            apps = []
            healthScore = nil
            return
        }

        var loaded: [AppProfile] = []
        var sawConnectionError = false
        for item in watched {
            do {
                let profile = try await APIClient.shared.getAppProfile(bundleId: item.bundleId)
                loaded.append(profile)
                await recordGradeChangeIfNeeded(
                    profile: profile,
                    watched: item,
                    modelContext: modelContext,
                    isPremium: isPremium
                )
            } catch APIError.serverUnavailable {
                sawConnectionError = true
                loaded.append(stubProfile(for: item))
            } catch {
                loaded.append(stubProfile(for: item))
            }
        }
        apps = loaded
        if sawConnectionError {
            errorMessage = APIError.serverUnavailable.errorDescription
        }
        await withTaskGroup(of: Void.self) { group in
            group.addTask { await self.loadHealthScore() }
            group.addTask { await self.loadExposure() }
            group.addTask { await self.loadProgress() }
        }
    }

    private func stubProfile(for item: WatchedApp) -> AppProfile {
        AppProfile(
            bundleId: item.bundleId,
            appName: item.appName,
            developerName: item.developerName,
            appStoreUrl: nil,
            iconUrl: item.iconUrl,
            category: nil,
            privacyPolicyUrl: nil,
            lastAnalyzedAt: nil,
            riskScore: nil,
            policySignals: nil,
            sdkMatches: nil,
            analyticsSdks: nil,
            discrepancies: nil,
            dataTypes: nil,
            scoreBreakdown: nil,
            analysisStatus: nil,
            jobId: nil
        )
    }

    private func loadHealthScore() async {
        let bundleIds = apps.map(\.bundleId)
        guard !bundleIds.isEmpty else {
            healthScore = nil
            return
        }
        healthScore = try? await APIClient.shared.getHealthScore(bundleIds: bundleIds)
    }

    private func loadExposure() async {
        let ids = apps.map(\.bundleId)
        guard !ids.isEmpty else {
            dataExposure = nil
            return
        }
        dataExposure = try? await APIClient.shared.quantifyExposure(bundleIds: ids)
    }

    private func loadProgress() async {
        let token = DeviceTokenStore.shared.token
        guard !token.isEmpty else { return }
        privacyProgress = try? await APIClient.shared.getProgressSummary(deviceToken: token)
    }

    @MainActor
    private func recordGradeChangeIfNeeded(
        profile: AppProfile,
        watched: WatchedApp,
        modelContext: ModelContext,
        isPremium: Bool
    ) async {
        guard isPremium, let newGrade = profile.riskScore?.overallGrade else { return }

        if let previous = watched.lastKnownGrade, previous != newGrade {
            let alert = GradeAlert(
                bundleId: profile.bundleId,
                appName: profile.appName,
                previousGrade: previous,
                newGrade: newGrade
            )
            modelContext.insert(alert)
        }

        watched.lastKnownGrade = newGrade
        try? modelContext.save()
    }

    var appsSortedBySeverity: [AppProfile] {
        apps.sorted { a, b in
            let tierA = severityTier(for: a)
            let tierB = severityTier(for: b)
            if tierA != tierB { return tierA < tierB }
            let gradeOrder = ["F", "D", "C", "B", "A"]
            let gA = gradeOrder.firstIndex(of: a.riskScore?.overallGrade ?? "A") ?? 4
            let gB = gradeOrder.firstIndex(of: b.riskScore?.overallGrade ?? "A") ?? 4
            if gA != gB { return gA < gB }
            return a.appName < b.appName
        }
    }

    private func severityTier(for app: AppProfile) -> Int {
        guard let score = app.riskScore else { return 3 }
        if score.wasOverridden { return 0 }
        switch score.overallGrade {
        case "F": return 1
        case "D": return 2
        case "C": return 3
        default:  return 4
        }
    }
}
