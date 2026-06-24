// Features/AppDetail/EvidenceTrailView.swift
// Shows the complete evidence trail for every fired signal.
// Phase 23B — PrivacyLens

import SwiftUI

struct EvidenceItem: Codable, Identifiable {
    let signalKey: String
    let tier: String
    let title: String
    let description: String
    let arc: String
    let penalty: Double
    let evidenceText: String?
    let sourceType: String
    let sourceLabel: String
    let sourceUrl: String?
    let accessedAt: String?
    let detectedAt: String
    let disclaimer: String

    var id: String { signalKey }

    var tierColor: Color {
        switch tier {
        case "critical": return Color(hex: "#FF3B30")
        case "high":     return Color(hex: "#FF9500")
        case "medium":   return Color(hex: "#FFD60A")
        default:         return Color(hex: "#34C759")
        }
    }
}

struct EvidenceTrailResponse: Codable {
    let bundleId: String
    let evidenceTrail: [EvidenceItem]
}

struct EvidenceTrailView: View {
    let items: [EvidenceItem]
    @State private var expandedId: String? = nil

    var body: some View {
        CardSection(title: "Evidence trail") {
            if items.isEmpty {
                HStack {
                    Image(systemName: "checkmark.seal.fill")
                        .foregroundStyle(Color(hex: "#34C759"))
                    Text("No risk signals detected in available public data.")
                        .font(DS.captionFont)
                        .foregroundStyle(.secondary)
                }
                .padding(DS.cardPadding)
            } else {
                VStack(spacing: 0) {
                    HStack(spacing: 8) {
                        Image(systemName: "doc.text.magnifyingglass")
                            .font(.system(size: 12))
                            .foregroundStyle(.secondary)
                        Text("All evidence is sourced from publicly available documents. These are assessments, not legal findings.")
                            .font(.system(size: 10))
                            .foregroundStyle(.secondary)
                            .lineSpacing(2)
                    }
                    .padding(DS.cardPadding)
                    .background(Color(.tertiarySystemFill))

                    Divider()

                    ForEach(items) { item in
                        EvidenceItemRow(
                            item: item,
                            isExpanded: expandedId == item.id,
                            onTap: {
                                withAnimation(.spring(duration: 0.25)) {
                                    expandedId = expandedId == item.id ? nil : item.id
                                }
                            }
                        )
                        if item.id != items.last?.id {
                            Divider().padding(.leading, DS.cardPadding)
                        }
                    }
                }
            }
        }
    }
}

struct EvidenceItemRow: View {
    let item: EvidenceItem
    let isExpanded: Bool
    let onTap: () -> Void

    var body: some View {
        Button(action: onTap) {
            VStack(alignment: .leading, spacing: 0) {
                HStack(spacing: 10) {
                    Rectangle()
                        .fill(item.tierColor)
                        .frame(width: 3, height: 36)
                        .clipShape(Capsule())

                    VStack(alignment: .leading, spacing: 2) {
                        Text(item.title)
                            .font(DS.captionFont.weight(.semibold))
                            .foregroundStyle(.primary)
                        Text(item.sourceLabel)
                            .font(.system(size: 10))
                            .foregroundStyle(.secondary)
                    }

                    Spacer()

                    Image(systemName: isExpanded ? "chevron.up" : "chevron.down")
                        .font(.system(size: 10, weight: .semibold))
                        .foregroundStyle(Color(.tertiaryLabel))
                }
                .padding(DS.cardPadding)

                if isExpanded {
                    VStack(alignment: .leading, spacing: 10) {
                        if let text = item.evidenceText {
                            VStack(alignment: .leading, spacing: 4) {
                                Text("Detected text or data")
                                    .font(.system(size: 10, weight: .semibold))
                                    .foregroundStyle(Color(.tertiaryLabel))
                                    .textCase(.uppercase)
                                    .tracking(0.5)
                                Text("\"\(text)\"")
                                    .font(DS.monoFont)
                                    .foregroundStyle(.secondary)
                                    .lineSpacing(3)
                                    .padding(8)
                                    .background(Color(.tertiarySystemFill))
                                    .clipShape(RoundedRectangle(cornerRadius: 6))
                            }
                        }

                        VStack(alignment: .leading, spacing: 4) {
                            Text("Source document")
                                .font(.system(size: 10, weight: .semibold))
                                .foregroundStyle(Color(.tertiaryLabel))
                                .textCase(.uppercase)
                                .tracking(0.5)
                            HStack {
                                Image(systemName: sourceIcon(item.sourceType))
                                    .font(.system(size: 11))
                                    .foregroundStyle(.secondary)
                                VStack(alignment: .leading, spacing: 1) {
                                    Text(item.sourceLabel)
                                        .font(DS.captionFont)
                                    if let accessed = item.accessedAt {
                                        Text("Accessed: \(formattedDate(accessed))")
                                            .font(.system(size: 10))
                                            .foregroundStyle(.secondary)
                                    }
                                }
                                Spacer()
                                if let urlStr = item.sourceUrl,
                                   let url = URL(string: urlStr) {
                                    Link("View ↗", destination: url)
                                        .font(.system(size: 11))
                                        .foregroundStyle(Color(hex: "#007AFF"))
                                }
                            }
                        }

                        Text(item.disclaimer)
                            .font(.system(size: 10))
                            .foregroundStyle(Color(.tertiaryLabel))
                            .lineSpacing(2)
                    }
                    .padding(.horizontal, DS.cardPadding)
                    .padding(.bottom, DS.cardPadding)
                    .transition(.opacity.combined(with: .move(edge: .top)))
                }
            }
        }
        .buttonStyle(.plain)
    }

    private func sourceIcon(_ type: String) -> String {
        switch type {
        case "nutrition_label":  return "app.badge.checkmark"
        case "policy_extraction",
             "consistency_check": return "doc.text"
        case "sdk_database":     return "antenna.radiowaves.left.and.right"
        default:                 return "shield.lefthalf.filled"
        }
    }

    private func formattedDate(_ iso: String) -> String {
        guard let date = ISO8601DateFormatter().date(from: iso) else {
            return iso
        }
        return date.formatted(date: .abbreviated, time: .omitted)
    }
}
