import SwiftUI

struct AlertsView: View {
    var body: some View {
        NavigationStack {
            ContentUnavailableView(
                "No alerts yet",
                systemImage: "bell.slash",
                description: Text("Policy change notifications will appear here when an app's privacy grade changes.")
            )
            .navigationTitle("Alerts")
        }
    }
}
