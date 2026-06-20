import Foundation
import Observation

@Observable
final class AppListViewModel {
    var apps: [AppProfile] = []
    var isLoading = false
    var errorMessage: String?

    func loadProfiles(for watched: [WatchedApp]) async {
        isLoading = true
        defer { isLoading = false }
        var loaded: [AppProfile] = []
        for item in watched {
            do {
                let profile = try await APIClient.shared.getAppProfile(bundleId: item.bundleId)
                loaded.append(profile)
            } catch {
                loaded.append(AppProfile(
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
                    discrepancies: nil,
                    dataTypes: nil,
                    analysisStatus: "pending"
                ))
            }
        }
        apps = loaded
    }
}
