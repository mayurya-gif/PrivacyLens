import SwiftUI

struct MainTabView: View {
    @State private var store = StoreKitManager.shared

    var body: some View {
        TabView {
            AppListView()
                .tabItem {
                    Label("Watchlist", systemImage: "shield.lefthalf.filled")
                }

            HistoryView()
                .tabItem {
                    Label("History", systemImage: "clock.arrow.circlepath")
                }

            AlertsView()
                .tabItem {
                    Label("Alerts", systemImage: "bell")
                }

            BreachMonitorView()
                .tabItem {
                    Label("Breaches", systemImage: "envelope.badge.shield.half.filled")
                }

            ToolsView()
                .tabItem {
                    Label("Tools", systemImage: "wrench.and.screwdriver")
                }
        }
        .task {
            await store.loadProducts()
            await store.refreshEntitlements()
        }
    }
}
