// Features/ActionCentre/ActionCentreView.swift
// Prioritised privacy improvement actions.
// Phase 24D — PrivacyLens

import SwiftUI

struct ActionCentreView: View {
    @State private var recommendations: [AppRecommendation] = []
    @State private var completedActions: Set<String> = []
    @State private var isLoading = true

    var pendingActions: [AppRecommendation] {
        recommendations.filter { !completedActions.contains(actionId($0)) }
    }

    var body: some View {
        ScrollView {
            VStack(spacing: DS.cardSpacing) {
                if isLoading {
                    ProgressView().padding(60)
                } else if pendingActions.isEmpty {
                    emptyState
                } else {
                    HStack {
                        VStack(alignment: .leading, spacing: 2) {
                            Text("\(pendingActions.count) action\(pendingActions.count == 1 ? "" : "s") to take")
                                .font(DS.titleFont)
                            Text("Each action improves your privacy score")
                                .font(DS.captionFont)
                                .foregroundStyle(.secondary)
                        }
                        Spacer()
                    }
                    .padding(DS.cardPadding)
                    .background(Color(.secondarySystemGroupedBackground))
                    .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
                    .padding(.horizontal, DS.pagePadding)

                    ForEach(pendingActions) { rec in
                        ActionCentreRow(
                            recommendation: rec,
                            onComplete: { id in
                                completedActions.insert(id)
                                Task { await recordAction(rec) }
                            }
                        )
                    }

                    if !completedActions.isEmpty {
                        Text("\(completedActions.count) action\(completedActions.count == 1 ? "" : "s") completed this session")
                            .font(DS.captionFont)
                            .foregroundStyle(Color(hex: "#34C759"))
                            .padding(.vertical, 8)
                    }
                }
            }
            .padding(.vertical, DS.cardSpacing)
        }
        .background(Color(.systemGroupedBackground))
        .navigationTitle("Action Centre")
        .navigationBarTitleDisplayMode(.large)
        .task { await loadActions() }
        .refreshable { await loadActions() }
    }

    private var emptyState: some View {
        VStack(spacing: 16) {
            Image(systemName: "checkmark.seal.fill")
                .font(.system(size: 56))
                .foregroundStyle(Color(hex: "#34C759"))
            Text("All caught up")
                .font(DS.heroFont)
            Text("No immediate actions needed. Scan more apps to get personalised recommendations.")
                .font(DS.bodyFont)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
                .padding(.horizontal, 40)
        }
        .padding(.top, 60)
    }

    static func loadPendingCount() async -> Int {
        let watchedIds = (try? await APIClient.shared.getWatchedBundleIds()) ?? []
        var allRecs: [AppRecommendation] = []
        for id in watchedIds.prefix(10) {
            let recs = (try? await APIClient.shared.getRecommendations(bundleId: id)) ?? []
            allRecs.append(contentsOf: recs)
        }
        var seen = Set<String>()
        return allRecs.filter { seen.insert($0.actionType).inserted }.count
    }

    private func loadActions() async {
        isLoading = true
        defer { isLoading = false }
        let watchedIds = (try? await APIClient.shared.getWatchedBundleIds()) ?? []
        var allRecs: [AppRecommendation] = []
        for id in watchedIds.prefix(10) {
            let recs = (try? await APIClient.shared.getRecommendations(bundleId: id)) ?? []
            allRecs.append(contentsOf: recs)
        }
        var seen = Set<String>()
        recommendations = allRecs
            .sorted { $0.priority < $1.priority }
            .filter { seen.insert($0.actionType).inserted }
    }

    private func actionId(_ rec: AppRecommendation) -> String {
        "\(rec.actionType)-\(rec.title)"
    }

    private func recordAction(_ rec: AppRecommendation) async {
        let token = DeviceTokenStore.shared.token
        let actionType: String = switch rec.actionType {
        case "revoke_permission": "permission_revoked"
        case "switch_app": "app_switched"
        case "delete_account": "deletion_requested"
        default: "permission_revoked"
        }
        try? await APIClient.shared.recordAction(
            deviceToken: token,
            actionType: actionType,
            description: rec.title
        )
    }
}

struct ActionCentreRow: View {
    let recommendation: AppRecommendation
    let onComplete: (String) -> Void
    @State private var completed = false

    private var actionId: String { "\(recommendation.actionType)-\(recommendation.title)" }

    var body: some View {
        HStack(alignment: .top, spacing: 14) {
            Text("\(recommendation.priority)")
                .font(.system(size: 13, weight: .bold))
                .foregroundStyle(.white)
                .frame(width: 28, height: 28)
                .background(actionColor)
                .clipShape(Circle())

            VStack(alignment: .leading, spacing: 5) {
                Text(recommendation.title)
                    .font(DS.bodyFont.weight(.medium))
                    .strikethrough(completed)
                    .foregroundStyle(completed ? .secondary : .primary)

                Text(recommendation.description)
                    .font(DS.captionFont)
                    .foregroundStyle(.secondary)
                    .lineSpacing(2)
                    .fixedSize(horizontal: false, vertical: true)

                if let alt = recommendation.alternativeApp {
                    HStack(spacing: 6) {
                        Image(systemName: "arrow.right.circle.fill")
                            .foregroundStyle(Color(hex: "#34C759"))
                            .font(.system(size: 12))
                        Text("Try \(alt.name) — \(alt.reason)")
                            .font(.system(size: 11))
                            .foregroundStyle(Color(hex: "#007AFF"))
                    }
                }

                if let key = recommendation.settingsKey,
                   let url = PrivacySettingsLink.forDataType(key) {
                    Button {
                        UIApplication.shared.open(url)
                        markComplete()
                    } label: {
                        Label("Open Settings", systemImage: "gear")
                            .font(DS.captionFont.weight(.medium))
                            .foregroundStyle(Color(hex: "#007AFF"))
                    }
                    .padding(.top, 2)
                } else if !completed {
                    Button("Mark as done") { markComplete() }
                        .font(DS.captionFont.weight(.medium))
                        .foregroundStyle(Color(hex: "#34C759"))
                        .padding(.top, 2)
                }
            }

            Spacer()

            if completed {
                Image(systemName: "checkmark.circle.fill")
                    .foregroundStyle(Color(hex: "#34C759"))
                    .font(.system(size: 20))
            }
        }
        .padding(DS.cardPadding)
        .background(Color(.secondarySystemGroupedBackground))
        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
        .padding(.horizontal, DS.pagePadding)
        .opacity(completed ? 0.6 : 1.0)
        .animation(.easeInOut(duration: 0.2), value: completed)
    }

    private func markComplete() {
        completed = true
        onComplete(actionId)
    }

    private var actionColor: Color {
        switch recommendation.actionType {
        case "delete_account": Color(hex: "#FF3B30")
        case "revoke_permission": Color(hex: "#FF9500")
        case "switch_app": Color(hex: "#34C759")
        default: Color(hex: "#007AFF")
        }
    }
}
