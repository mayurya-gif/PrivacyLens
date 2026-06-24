import SwiftUI

struct ToolsView: View {
    @State private var store = StoreKitManager.shared
    @State private var showPaywall = false

    var body: some View {
        NavigationStack {
            List {
                Section {
                    NavigationLink {
                        DataRemovalView()
                    } label: {
                        Label {
                            VStack(alignment: .leading, spacing: 2) {
                                Text("Data broker removal")
                                    .font(DS.bodyFont.weight(.medium))
                                Text("Scan 200+ broker sites and request removal")
                                    .font(DS.captionFont)
                                    .foregroundStyle(.secondary)
                            }
                        } icon: {
                            Image(systemName: "person.crop.circle.badge.minus")
                                .foregroundStyle(Color(hex: "#007AFF"))
                        }
                    }
                } header: {
                    Text("Premium")
                } footer: {
                    if !store.isPremium {
                        Text("Data broker removal saves ~21 hours/year vs doing it manually.")
                    }
                }

                Section {
                    NavigationLink {
                        RightsRequestListView()
                    } label: {
                        Label {
                            VStack(alignment: .leading, spacing: 2) {
                                Text("Privacy rights letters")
                                    .font(DS.bodyFont.weight(.medium))
                                Text("Pre-filled GDPR & CCPA request templates")
                                    .font(DS.captionFont)
                                    .foregroundStyle(.secondary)
                            }
                        } icon: {
                            Image(systemName: "doc.text.fill")
                                .foregroundStyle(Color(hex: "#5856D6"))
                        }
                    }
                } footer: {
                    Text("Generate legally grounded letters to send to app developers.")
                }

                #if DEBUG
                Section {
                    NavigationLink {
                        DeveloperAPISettingsView()
                    } label: {
                        Label("API URL", systemImage: "network")
                    }
                } header: {
                    Text("Developer")
                } footer: {
                    Text("Required for iPhone device testing. Use your Mac's LAN IP, not localhost.")
                }
                #endif
            }
            .navigationTitle("Tools")
            .navigationBarTitleDisplayMode(.large)
            .sheet(isPresented: $showPaywall) {
                PaywallView(reason: "Data broker removal is included with PrivacyLens Pro.")
            }
            .onAppear {
                if !store.isPremium {
                    // Allow browsing tools list; paywall on data removal navigation handled in view
                }
            }
        }
    }
}

struct RightsRequestListView: View {
    @State private var types: [RightsRequestType] = []
    @State private var isLoading = true

    var body: some View {
        Group {
            if isLoading {
                ProgressView()
            } else {
                List(types) { type in
                    NavigationLink(type.title) {
                        RightsRequestFormView(requestType: type)
                    }
                }
            }
        }
        .navigationTitle("Privacy rights")
        .navigationBarTitleDisplayMode(.inline)
        .task {
            types = (try? await APIClient.shared.getRightsRequestTypes()) ?? []
            isLoading = false
        }
    }
}

struct RightsRequestFormView: View {
    let requestType: RightsRequestType
    var initialBundleId: String = ""

    @State private var bundleId = ""
    @State private var userName = ""
    @State private var userEmail = ""
    @State private var template: RightsTemplate?
    @State private var isLoading = false
    @State private var errorMessage: String?
    @State private var showShare = false

    var body: some View {
        Form {
            Section("App") {
                TextField("Bundle ID (e.g. com.example.app)", text: $bundleId)
                    .autocapitalization(.none)
                    .font(DS.monoFont)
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
                .disabled(bundleId.isEmpty || userName.isEmpty || userEmail.isEmpty || isLoading)
            }

            if let error = errorMessage {
                Section {
                    Text(error).foregroundStyle(.red).font(DS.captionFont)
                }
            }

            if let template {
                Section("Preview") {
                    Text(template.subject).font(DS.titleFont)
                    Text(template.body)
                        .font(DS.captionFont)
                        .foregroundStyle(.secondary)
                        .textSelection(.enabled)
                }

                Section {
                    ShareLink(item: template.body, subject: Text(template.subject)) {
                        Label("Share letter", systemImage: "square.and.arrow.up")
                    }
                    if let url = template.privacyPolicyUrl, let link = URL(string: url) {
                        Link("Open privacy policy", destination: link)
                    }
                } footer: {
                    Text(template.recipientHint)
                }
            }
        }
        .navigationTitle(requestType.title)
        .navigationBarTitleDisplayMode(.inline)
        .onAppear {
            if bundleId.isEmpty { bundleId = initialBundleId }
        }
    }

    private func generate() async {
        isLoading = true
        errorMessage = nil
        defer { isLoading = false }
        do {
            template = try await APIClient.shared.generateRightsRequest(
                bundleId: bundleId,
                requestType: requestType.id,
                userName: userName,
                userEmail: userEmail
            )
        } catch {
            errorMessage = "Could not generate letter. Check the bundle ID and try again."
        }
    }
}
