// Features/Digest/WeeklyDigestView.swift
// Shown when user taps a weekly digest push notification.
// Phase 24E — PrivacyLens

import SwiftUI

struct WeeklyDigestView: View {
    let breachCount: Int
    let changeCount: Int
    @State private var breachResults: [BreachResult] = []
    @State private var policyChanges: [PolicyChange] = []
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: DS.cardSpacing) {
                    weekHeader

                    if !breachResults.isEmpty {
                        CardSection(title: "New breaches") {
                            ForEach(Array(breachResults.prefix(3))) { breach in
                                HStack(spacing: 12) {
                                    Image(systemName: "exclamationmark.triangle.fill")
                                        .foregroundStyle(Color(hex: "#FF3B30"))
                                    VStack(alignment: .leading, spacing: 2) {
                                        Text(breach.breachName)
                                            .font(DS.captionFont.weight(.semibold))
                                        Text(breach.emailMasked)
                                            .font(.system(size: 11))
                                            .foregroundStyle(.secondary)
                                    }
                                    Spacer()
                                }
                                .padding(DS.cardPadding)
                                if breach.id != breachResults.prefix(3).last?.id {
                                    Divider().padding(.leading, DS.cardPadding)
                                }
                            }
                        }
                    }

                    if !policyChanges.isEmpty {
                        ChangeTimelineView(changes: policyChanges)
                    }

                    if breachResults.isEmpty && policyChanges.isEmpty {
                        VStack(spacing: 12) {
                            Image(systemName: "checkmark.seal.fill")
                                .font(.system(size: 48))
                                .foregroundStyle(Color(hex: "#34C759"))
                            Text("All clear this week")
                                .font(DS.heroFont)
                            Text("No policy changes or new breaches detected.")
                                .font(DS.bodyFont)
                                .foregroundStyle(.secondary)
                        }
                        .padding(40)
                    }
                }
                .padding(.vertical, DS.sectionSpacing)
            }
            .background(Color(.systemGroupedBackground))
            .navigationTitle("Weekly digest")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .primaryAction) {
                    Button("Done") { dismiss() }
                }
            }
            .task { await loadDigestContent() }
        }
    }

    private var weekHeader: some View {
        HStack {
            VStack(alignment: .leading, spacing: 3) {
                Text(weekLabel)
                    .font(DS.captionFont)
                    .foregroundStyle(.secondary)
                Text("Privacy summary")
                    .font(DS.heroFont)
            }
            Spacer()
            VStack(alignment: .trailing, spacing: 3) {
                if breachCount > 0 {
                    Label("\(breachCount) breach\(breachCount == 1 ? "" : "es")",
                          systemImage: "exclamationmark.triangle.fill")
                        .font(.system(size: 11, weight: .semibold))
                        .foregroundStyle(Color(hex: "#FF3B30"))
                }
                if changeCount > 0 {
                    Label("\(changeCount) change\(changeCount == 1 ? "" : "s")",
                          systemImage: "doc.text")
                        .font(.system(size: 11))
                        .foregroundStyle(.secondary)
                }
            }
        }
        .padding(DS.cardPadding)
        .background(Color(.secondarySystemGroupedBackground))
        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
        .padding(.horizontal, DS.pagePadding)
    }

    private var weekLabel: String {
        let formatter = DateFormatter()
        formatter.dateFormat = "'Week of' MMM d, yyyy"
        return formatter.string(from: Date())
    }

    private func loadDigestContent() async {
        let token = DeviceTokenStore.shared.token
        let all = (try? await APIClient.shared.getBreachResults(deviceToken: token)) ?? []
        breachResults = all.filter { result in
            let days = Calendar.current.dateComponents([.day], from: result.firstDetected, to: Date()).day ?? 8
            return days <= 7
        }
    }
}
