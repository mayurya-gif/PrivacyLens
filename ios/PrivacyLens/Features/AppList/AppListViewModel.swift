import Foundation
import Observation
import SwiftData

@Observable
final class AppListViewModel {
    var apps: [AppProfile] = []
    var healthScore: HealthScore?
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
        await loadHealthScore()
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
}
