import SwiftUI

struct DataRemovalView: View {
    @State private var store = StoreKitManager.shared
    @State private var showPaywall = false
    @State private var firstName = ""
    @State private var lastName = ""
    @State private var city = ""
    @State private var state = ""
    @State private var birthYear = ""
    @State private var status: RemovalStatus?
    @State private var isLoading = false
    @State private var errorMessage: String?

    var body: some View {
        Group {
            if !store.isPremium {
                premiumGate
            } else if let status, status.status != "not_started" {
                statusView(status)
            } else {
                enrollmentForm
            }
        }
        .navigationTitle("Data removal")
        .navigationBarTitleDisplayMode(.inline)
        .sheet(isPresented: $showPaywall) {
            PaywallView(reason: "Remove your data from 200+ broker sites with PrivacyLens Pro.")
        }
        .task { await refreshStatus() }
        .refreshable { await refreshStatus() }
    }

    private var premiumGate: some View {
        VStack(spacing: 20) {
            Image(systemName: "person.crop.circle.badge.minus")
                .font(.system(size: 56))
                .foregroundStyle(.secondary)
            Text("Data broker removal")
                .font(DS.heroFont)
            Text("PrivacyLens Pro scans 200+ data broker sites and submits removal requests on your behalf — saving ~21 hours per year.")
                .font(DS.bodyFont)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
                .padding(.horizontal, 32)
            Button("Upgrade to Pro") { showPaywall = true }
                .buttonStyle(.borderedProminent)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Color(.systemGroupedBackground))
    }

    private var enrollmentForm: some View {
        Form {
            Section {
                Text("We only need basic info brokers use to find listings — never your SSN.")
                    .font(DS.captionFont)
                    .foregroundStyle(.secondary)
            }

            Section("Your name") {
                TextField("First name", text: $firstName)
                TextField("Last name", text: $lastName)
            }

            Section("Location") {
                TextField("City", text: $city)
                TextField("State (e.g. CA)", text: $state)
                    .autocapitalization(.allCharacters)
            }

            Section("Birth year") {
                TextField("YYYY", text: $birthYear)
                    .keyboardType(.numberPad)
            }

            if let error = errorMessage {
                Section {
                    Text(error).foregroundStyle(.red).font(DS.captionFont)
                }
            }

            Section {
                Button(isLoading ? "Starting scan…" : "Start removal scan") {
                    Task { await startRemoval() }
                }
                .disabled(!canSubmit || isLoading)
            }
        }
    }

    private func statusView(_ status: RemovalStatus) -> some View {
        ScrollView {
            VStack(spacing: DS.sectionSpacing) {
                VStack(spacing: 12) {
                    Image(systemName: statusIcon(status.status))
                        .font(.system(size: 48))
                        .foregroundStyle(Color(hex: "#007AFF"))
                    Text(statusLabel(status.status))
                        .font(DS.heroFont)
                    if status.status == "scanning" {
                        ProgressView()
                    }
                }
                .padding(.top, 32)

                HStack(spacing: DS.cardSpacing) {
                    statCard(title: "Sites found", value: status.sitesFound ?? 0)
                    statCard(title: "Removed", value: status.sitesRemoved ?? 0)
                }
                .padding(.horizontal, DS.pagePadding)

                if let provider = status.provider {
                    Text("Powered by \(provider)")
                        .font(DS.captionFont)
                        .foregroundStyle(.secondary)
                }
            }
        }
        .background(Color(.systemGroupedBackground))
    }

    private func statCard(title: String, value: Int) -> some View {
        VStack(spacing: 6) {
            Text("\(value)")
                .font(.system(size: 32, weight: .bold))
            Text(title)
                .font(DS.captionFont)
                .foregroundStyle(.secondary)
        }
        .frame(maxWidth: .infinity)
        .padding(DS.cardPadding)
        .background(Color(.secondarySystemGroupedBackground))
        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
    }

    private var canSubmit: Bool {
        !firstName.isEmpty && !lastName.isEmpty && !city.isEmpty
            && !state.isEmpty && Int(birthYear) != nil
    }

    private func startRemoval() async {
        guard let year = Int(birthYear) else { return }
        isLoading = true
        errorMessage = nil
        let token = DeviceTokenStore.shared.token
        guard !token.isEmpty else {
            errorMessage = "Enable push notifications so we can track your removal progress."
            isLoading = false
            return
        }
        do {
            _ = try await APIClient.shared.startDataRemoval(
                deviceToken: token,
                firstName: firstName,
                lastName: lastName,
                city: city,
                state: state,
                birthYear: year
            )
            await refreshStatus()
        } catch {
            errorMessage = "Could not start removal scan. Try again later."
        }
        isLoading = false
    }

    private func refreshStatus() async {
        guard store.isPremium else { return }
        let token = DeviceTokenStore.shared.token
        guard !token.isEmpty else { return }
        status = try? await APIClient.shared.getRemovalStatus(deviceToken: token)
    }

    private func statusLabel(_ status: String) -> String {
        switch status {
        case "scanning": return "Scanning broker sites…"
        case "unconfigured": return "Service unavailable"
        case "not_started": return "Not started"
        default: return status.capitalized
        }
    }

    private func statusIcon(_ status: String) -> String {
        switch status {
        case "scanning": return "magnifyingglass.circle.fill"
        default: return "checkmark.shield.fill"
        }
    }
}
