import SwiftUI

struct MainTabView: View {
    @State private var store = StoreKitManager.shared

    var body: some View {
        TabView {
            AppListView()
                .tabItem {
                    Label("Watchlist", systemImage: "shield.lefthalf.filled")
                }

            AlertsView()
                .tabItem {
                    Label("Alerts", systemImage: "bell")
                }
        }
        .task {
            await store.loadProducts()
            await store.refreshEntitlements()
        }
    }
}
