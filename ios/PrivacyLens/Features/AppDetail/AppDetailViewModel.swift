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
    var isLoading = false

    init(app: AppProfile) {
        self.app = app
        self.riskScore = app.riskScore
        self.policySignals = app.policySignals
        self.sdkMatches = app.sdkMatches ?? []
        self.dataTypes = app.dataTypes ?? []
        self.criticalFlags = (app.discrepancies ?? []).filter { $0.severity == "critical" }
    }

    func load() async {
        guard riskScore == nil else { return }
        isLoading = true
        defer { isLoading = false }
        do {
            let profile = try await APIClient.shared.getAppProfile(bundleId: app.bundleId)
            riskScore = profile.riskScore
            policySignals = profile.policySignals
            sdkMatches = profile.sdkMatches ?? []
            dataTypes = profile.dataTypes ?? []
            criticalFlags = (profile.discrepancies ?? []).filter { $0.severity == "critical" }
        } catch {
            // Keep cached/partial data
        }
    }
}
