import SwiftUI

struct BreachMonitorView: View {
    @State private var results: [BreachResult] = []
    @State private var isLoading = false
    @State private var showEmailEntry = false
    @State private var emailInput = ""
    @State private var errorMessage: String?
    @State private var store = StoreKitManager.shared
    @State private var showPaywall = false
    @State private var registeredEmailCount = 0

    private var canAddEmail: Bool {
        store.isPremium || registeredEmailCount < FreemiumConfig.freeBreachEmailLimit
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: DS.sectionSpacing) {
                    if let error = errorMessage {
                        apiErrorBanner(error)
                    }
                    if results.isEmpty && !isLoading {
                        emptyState
                    } else {
                        breachList
                    }
                }
                .padding(.vertical, DS.sectionSpacing)
            }
            .background(Color(.systemGroupedBackground))
            .navigationTitle("Breach monitor")
            .navigationBarTitleDisplayMode(.large)
            .toolbar {
                ToolbarItem(placement: .primaryAction) {
                    Button {
                        if canAddEmail {
                            showEmailEntry = true
                        } else {
                            showPaywall = true
                        }
                    } label: {
                        Image(systemName: "plus")
                            .fontWeight(.semibold)
                    }
                }
            }
            .sheet(isPresented: $showEmailEntry) {
                emailEntrySheet
            }
            .sheet(isPresented: $showPaywall) {
                PaywallView(reason: "Free plan supports monitoring \(FreemiumConfig.freeBreachEmailLimit) email address.")
            }
            .task { await loadResults() }
        }
    }

    private var emptyState: some View {
        VStack(spacing: 16) {
            Image(systemName: "envelope.badge.shield.half.filled")
                .font(.system(size: 56))
                .foregroundStyle(.secondary)
            Text("Monitor your email addresses")
                .font(DS.heroFont)
            Text("Add your email addresses to check whether they appear in known data breaches.")
                .font(DS.bodyFont)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
                .padding(.horizontal, 40)
            Button("Add email address") {
                if canAddEmail {
                    showEmailEntry = true
                } else {
                    showPaywall = true
                }
            }
            .buttonStyle(.borderedProminent)
            .tint(Color(hex: "#007AFF"))
        }
    }

    private func apiErrorBanner(_ message: String) -> some View {
        HStack(alignment: .top, spacing: 8) {
            Image(systemName: "wifi.exclamationmark")
            Text(message)
                .font(DS.captionFont)
        }
        .foregroundStyle(.primary)
        .padding(DS.cardPadding)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Color(.secondarySystemGroupedBackground))
        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
        .padding(.horizontal, DS.pagePadding)
    }

    private var breachList: some View {
        VStack(spacing: DS.cardSpacing) {
            let sensitiveCount = results.filter(\.isSensitive).count
            HStack(spacing: 12) {
                Image(systemName: sensitiveCount > 0 ? "exclamationmark.triangle.fill" : "checkmark.shield.fill")
                    .font(.system(size: 22))
                    .foregroundStyle(sensitiveCount > 0 ? Color(hex: "#FF3B30") : Color(hex: "#34C759"))
                VStack(alignment: .leading, spacing: 2) {
                    Text("\(results.count) breach\(results.count == 1 ? "" : "es") found")
                        .font(DS.titleFont)
                    if sensitiveCount > 0 {
                        Text("\(sensitiveCount) contain sensitive data")
                            .font(DS.captionFont)
                            .foregroundStyle(Color(hex: "#FF3B30"))
                    }
                }
                Spacer()
            }
            .padding(DS.cardPadding)
            .background(Color(.secondarySystemGroupedBackground))
            .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
            .padding(.horizontal, DS.pagePadding)

            ForEach(results) { breach in
                BreachCard(breach: breach)
            }
        }
    }

    private var emailEntrySheet: some View {
        NavigationStack {
            VStack(spacing: 20) {
                VStack(alignment: .leading, spacing: 8) {
                    Text("Your email is sent securely to check against known breaches. Only a hash is stored on our servers.")
                        .font(DS.captionFont)
                        .foregroundStyle(.secondary)
                    TextField("Email address", text: $emailInput)
                        .keyboardType(.emailAddress)
                        .textContentType(.emailAddress)
                        .autocapitalization(.none)
                        .padding()
                        .background(Color(.secondarySystemGroupedBackground))
                        .clipShape(RoundedRectangle(cornerRadius: 10))
                }
                if let error = errorMessage {
                    Text(error)
                        .font(DS.captionFont)
                        .foregroundStyle(Color(hex: "#FF3B30"))
                }
                Spacer()
            }
            .padding(DS.pagePadding)
            .navigationTitle("Add email")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") { showEmailEntry = false }
                }
                ToolbarItem(placement: .primaryAction) {
                    Button("Check") {
                        Task { await registerEmail() }
                    }
                    .disabled(emailInput.isEmpty || isLoading)
                }
            }
        }
        .presentationDetents([.medium])
    }

    private func loadResults() async {
        isLoading = true
        defer { isLoading = false }
        let token = DeviceTokenStore.shared.token
        do {
            results = try await APIClient.shared.getBreachResults(deviceToken: token)
            registeredEmailCount = Set(results.map(\.emailMasked)).count
            errorMessage = nil
        } catch let error as APIError {
            results = []
            if case .serverUnavailable = error {
                errorMessage = error.errorDescription
            }
        } catch {
            results = []
        }
    }

    private func registerEmail() async {
        isLoading = true
        errorMessage = nil
        let token = DeviceTokenStore.shared.token
        guard !token.isEmpty else {
            errorMessage = "Push notifications must be enabled to register for breach monitoring."
            isLoading = false
            return
        }
        do {
            _ = try await APIClient.shared.registerEmailForBreaches(
                email: emailInput, deviceToken: token
            )
            showEmailEntry = false
            emailInput = ""
            await loadResults()
        } catch {
            errorMessage = "Could not check this email address. Please try again."
        }
        isLoading = false
    }
}

struct BreachCard: View {
    let breach: BreachResult

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack {
                VStack(alignment: .leading, spacing: 3) {
                    Text(breach.breachName)
                        .font(DS.titleFont)
                    Text(breach.emailMasked)
                        .font(DS.captionFont)
                        .foregroundStyle(.secondary)
                }
                Spacer()
                if breach.isSensitive {
                    Label("Sensitive", systemImage: "exclamationmark.triangle.fill")
                        .font(.system(size: 11, weight: .medium))
                        .foregroundStyle(.white)
                        .padding(.horizontal, 8).padding(.vertical, 3)
                        .background(Color(hex: "#FF3B30"))
                        .clipShape(Capsule())
                }
            }
            Text("Breached: \(breach.displayDate)")
                .font(DS.captionFont)
                .foregroundStyle(.secondary)
            if !breach.dataClasses.isEmpty {
                ScrollView(.horizontal, showsIndicators: false) {
                    HStack(spacing: 6) {
                        ForEach(breach.dataClasses, id: \.self) { cls in
                            Text(cls)
                                .font(.system(size: 11))
                                .padding(.horizontal, 8).padding(.vertical, 3)
                                .background(Color(.tertiarySystemFill))
                                .clipShape(Capsule())
                        }
                    }
                }
            }
        }
        .padding(DS.cardPadding)
        .background(Color(.secondarySystemGroupedBackground))
        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
        .padding(.horizontal, DS.pagePadding)
    }
}

enum DeviceTokenStore {
    static let shared = DeviceTokenStoreImpl()
}

final class DeviceTokenStoreImpl: @unchecked Sendable {
    private let key = "privacylens.deviceToken"

    var token: String {
        UserDefaults.standard.string(forKey: key) ?? ""
    }

    func save(_ token: String) {
        UserDefaults.standard.set(token, forKey: key)
    }
}
