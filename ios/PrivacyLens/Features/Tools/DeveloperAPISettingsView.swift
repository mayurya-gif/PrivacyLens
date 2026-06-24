import SwiftUI

#if DEBUG
struct DeveloperAPISettingsView: View {
    @State private var apiURL = APIConfig.savedOverride ?? ""
    @State private var webURL = WebConfig.savedOverride ?? ""
    @State private var statusMessage: String?
    @State private var isTesting = false

    var body: some View {
        Form {
            Section {
                TextField("http://192.168.1.42:8000", text: $apiURL)
                    .textInputAutocapitalization(.never)
                    .autocorrectionDisabled()
                    .keyboardType(.URL)
                    .font(DS.monoFont)
            } header: {
                Text("API URL")
            } footer: {
                Text("Use your Mac's LAN IP from `npm run dev:api:device`. Simulator can use http://localhost:8000.")
            }

            Section {
                TextField("http://192.168.1.42:3000", text: $webURL)
                    .textInputAutocapitalization(.never)
                    .autocorrectionDisabled()
                    .keyboardType(.URL)
                    .font(DS.monoFont)
            } header: {
                Text("Web dashboard URL")
            } footer: {
                Text("Methodology and transparency pages. Defaults to the same host as the API on port 3000.")
            }

            Section {
                Button("Save") {
                    APIConfig.saveBaseURL(apiURL)
                    WebConfig.saveBaseURL(webURL)
                    statusMessage = "Saved. Return to Watchlist and pull to refresh."
                }

                Button("Test connection") {
                    Task { await testConnection() }
                }
                .disabled(isTesting)

                if !apiURL.isEmpty {
                    Button("Clear override", role: .destructive) {
                        apiURL = ""
                        APIConfig.saveBaseURL("")
                        statusMessage = "Cleared. Using scheme default."
                    }
                }
            }

            Section("Current") {
                LabeledContent("API") {
                    Text(APIConfig.baseURL.absoluteString)
                        .font(DS.monoFont)
                        .textSelection(.enabled)
                }
                LabeledContent("Web") {
                    Text(WebConfig.baseURL.absoluteString)
                        .font(DS.monoFont)
                        .textSelection(.enabled)
                }
            }

            if let statusMessage {
                Section {
                    Text(statusMessage)
                        .font(DS.captionFont)
                        .foregroundStyle(.secondary)
                }
            }
        }
        .navigationTitle("Developer")
        .navigationBarTitleDisplayMode(.inline)
    }

    private func testConnection() async {
        isTesting = true
        defer { isTesting = false }
        APIConfig.saveBaseURL(apiURL)
        let ok = await APIClient.shared.pingHealth()
        statusMessage = ok ? "Connected successfully." : APIError.serverUnavailable.errorDescription
    }
}
#endif
