import SwiftUI

struct FamilySafetyView: View {
    let signals: [FamilySafetySignal]

    var body: some View {
        CardSection(title: "Family safety") {
            if signals.isEmpty {
                HStack(spacing: 10) {
                    Image(systemName: "checkmark.shield.fill")
                        .foregroundStyle(Color(hex: "#34C759"))
                    Text("No COPPA-related concerns detected for this app.")
                        .font(DS.captionFont)
                        .foregroundStyle(.secondary)
                }
                .padding(DS.cardPadding)
            } else {
                ForEach(signals) { signal in
                    HStack(alignment: .top, spacing: 12) {
                        Image(systemName: "exclamationmark.triangle.fill")
                            .foregroundStyle(Color(hex: "#FF3B30"))
                            .padding(.top, 2)
                        VStack(alignment: .leading, spacing: 4) {
                            Text(signalTitle(signal.signalKey))
                                .font(DS.bodyFont.weight(.medium))
                            if let evidence = signal.evidence {
                                Text(evidence)
                                    .font(DS.captionFont)
                                    .foregroundStyle(.secondary)
                                    .lineSpacing(3)
                            }
                        }
                    }
                    .padding(DS.cardPadding)
                    if signal.id != signals.last?.id {
                        Divider().padding(.leading, 48)
                    }
                }
            }
        }
    }

    private func signalTitle(_ key: String) -> String {
        switch key {
        case "coppa_risk": return "COPPA compliance risk"
        case "age_gate_absent": return "No age verification"
        case "third_party_ads_minors": return "Ads shown to minors"
        default: return key.replacingOccurrences(of: "_", with: " ").capitalized
        }
    }
}

struct AppRightsRequestSheet: View {
    let bundleId: String
    @Environment(\.dismiss) private var dismiss

    @State private var types: [RightsRequestType] = []
    @State private var selectedTypeId = ""
    @State private var userName = ""
    @State private var userEmail = ""
    @State private var template: RightsTemplate?
    @State private var isLoading = false
    @State private var errorMessage: String?

    var body: some View {
        NavigationStack {
            Form {
                Section("Request type") {
                    Picker("Type", selection: $selectedTypeId) {
                        ForEach(types) { type in
                            Text(type.title).tag(type.id)
                        }
                    }
                }

                Section("Your details") {
                    TextField("Full name", text: $userName)
                    TextField("Email address", text: $userEmail)
                        .keyboardType(.emailAddress)
                        .autocapitalization(.none)
                }

                Section {
                    Button("Generate letter") {
                        Task { await generate() }
                    }
                    .disabled(selectedTypeId.isEmpty || userName.isEmpty || userEmail.isEmpty || isLoading)
                }

                if let error = errorMessage {
                    Section { Text(error).foregroundStyle(.red).font(DS.captionFont) }
                }

                if let template {
                    Section("Letter") {
                        Text(template.subject).font(DS.titleFont)
                        Text(template.body).font(DS.captionFont).textSelection(.enabled)
                    }
                    Section {
                        ShareLink(item: template.body, subject: Text(template.subject)) {
                            Label("Share", systemImage: "square.and.arrow.up")
                        }
                    } footer: {
                        Text(template.recipientHint)
                    }
                }
            }
            .navigationTitle("Rights request")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Done") { dismiss() }
                }
            }
            .task {
                types = (try? await APIClient.shared.getRightsRequestTypes()) ?? []
                selectedTypeId = types.first?.id ?? ""
            }
        }
    }

    private func generate() async {
        isLoading = true
        errorMessage = nil
        defer { isLoading = false }
        do {
            template = try await APIClient.shared.generateRightsRequest(
                bundleId: bundleId,
                requestType: selectedTypeId,
                userName: userName,
                userEmail: userEmail
            )
        } catch {
            errorMessage = "Could not generate letter. Please try again."
        }
    }
}
