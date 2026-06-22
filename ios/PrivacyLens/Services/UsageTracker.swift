import Foundation

enum FreemiumConfig {
    static let freeDailyAnalyses = 5
    static let freeWatchlistLimit = 5
    static let freeBreachEmailLimit = 1
    static let proProductId = PrivacyLensProduct.monthlyID
    static let proProductIds = PrivacyLensProduct.allIDs
}

final class UsageTracker: @unchecked Sendable {
    static let shared = UsageTracker()

    private let countKey = "dailyAnalysisCount"
    private let dateKey = "dailyAnalysisDate"

    func remainingFreeAnalyses(isPremium: Bool) -> Int {
        guard !isPremium else { return .max }
        resetIfNewDay()
        let used = UserDefaults.standard.integer(forKey: countKey)
        return max(0, FreemiumConfig.freeDailyAnalyses - used)
    }

    func canAnalyze(isPremium: Bool) -> Bool {
        isPremium || remainingFreeAnalyses(isPremium: false) > 0
    }

    func canAddToWatchlist(currentCount: Int, isPremium: Bool) -> Bool {
        isPremium || currentCount < FreemiumConfig.freeWatchlistLimit
    }

    func recordAnalysis(isPremium: Bool) {
        guard !isPremium else { return }
        resetIfNewDay()
        let used = UserDefaults.standard.integer(forKey: countKey)
        UserDefaults.standard.set(used + 1, forKey: countKey)
    }

    private func resetIfNewDay() {
        let today = Calendar.current.startOfDay(for: .now)
        let stored = UserDefaults.standard.object(forKey: dateKey) as? Date
        if stored != today {
            UserDefaults.standard.set(today, forKey: dateKey)
            UserDefaults.standard.set(0, forKey: countKey)
        }
    }
}
