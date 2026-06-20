import SwiftUI
import SwiftData

struct AlertsView: View {
    @Query(sort: \GradeAlert.detectedAt, order: .reverse) private var alerts: [GradeAlert]
    @State private var store = StoreKitManager.shared
    @State private var showPaywall = false

    var body: some View {
        NavigationStack {
            Group {
                if !store.isPremium {
                    premiumGate
                } else if alerts.isEmpty {
                    ContentUnavailableView(
                        "No alerts yet",
                        systemImage: "bell.slash",
                        description: Text("We'll notify you when a watched app's privacy grade changes.")
                    )
                } else {
                    List(alerts) { alert in
                        VStack(alignment: .leading, spacing: 6) {
                            Text(alert.appName)
                                .font(DS.titleFont)
                            HStack(spacing: 8) {
                                Text(alert.previousGrade)
                                    .font(DS.monoFont)
                                    .foregroundStyle(DS.gradeColor(alert.previousGrade))
                                Image(systemName: "arrow.right")
                                    .font(.caption)
                                    .foregroundStyle(.secondary)
                                Text(alert.newGrade)
                                    .font(DS.monoFont.weight(.bold))
                                    .foregroundStyle(DS.gradeColor(alert.newGrade))
                            }
                            Text(alert.detectedAt.formatted(date: .abbreviated, time: .shortened))
                                .font(DS.captionFont)
                                .foregroundStyle(.secondary)
                        }
                        .padding(.vertical, 4)
                    }
                }
            }
            .navigationTitle("Alerts")
            .sheet(isPresented: $showPaywall) {
                PaywallView(reason: "Grade change alerts are a Pro feature.")
            }
            .task { await store.refreshEntitlements() }
        }
    }

    private var premiumGate: some View {
        ContentUnavailableView {
            Label("Pro feature", systemImage: "bell.badge")
        } description: {
            Text("Upgrade to get notified when an app's privacy grade changes.")
        } actions: {
            Button("View PrivacyLens Pro") { showPaywall = true }
                .buttonStyle(.borderedProminent)
        }
    }
}
