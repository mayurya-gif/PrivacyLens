import SwiftUI

struct MainTabView: View {
    @State private var store = StoreKitManager.shared
    @State private var pendingActionCount = 0
    @State private var selectedTab = 0
    @State private var showWeeklyDigest = false
    @State private var digestBreachCount = 0
    @State private var digestChangeCount = 0

    var body: some View {
        TabView(selection: $selectedTab) {
            AppListView()
                .tabItem {
                    Label("Watchlist", systemImage: "shield.lefthalf.filled")
                }
                .tag(0)

            NavigationStack {
                ActionCentreView()
            }
            .tabItem {
                Label("Actions", systemImage: "checklist.checked")
            }
            .badge(pendingActionCount > 0 ? pendingActionCount : 0)
            .tag(1)

            HistoryView()
                .tabItem {
                    Label("History", systemImage: "clock.arrow.circlepath")
                }
                .tag(2)

            AlertsView()
                .tabItem {
                    Label("Alerts", systemImage: "bell")
                }
                .tag(3)

            BreachMonitorView()
                .tabItem {
                    Label("Breaches", systemImage: "envelope.badge.shield.half.filled")
                }
                .tag(4)

            ToolsView()
                .tabItem {
                    Label("Tools", systemImage: "wrench.and.screwdriver")
                }
                .tag(5)
        }
        .task {
            await store.loadProducts()
            await store.refreshEntitlements()
            await refreshPendingActions()
        }
        .onReceive(NotificationCenter.default.publisher(for: .openBreachMonitor)) { _ in
            selectedTab = 4
        }
        .onReceive(NotificationCenter.default.publisher(for: .openWeeklyDigest)) { note in
            if let info = note.object as? [AnyHashable: Any] {
                digestBreachCount = Int(info["breach_count"] as? String ?? "0") ?? 0
                digestChangeCount = Int(info["change_count"] as? String ?? "0") ?? 0
            }
            showWeeklyDigest = true
        }
        .sheet(isPresented: $showWeeklyDigest) {
            WeeklyDigestView(breachCount: digestBreachCount, changeCount: digestChangeCount)
        }
    }

    private func refreshPendingActions() async {
        pendingActionCount = await ActionCentreView.loadPendingCount()
    }
}
