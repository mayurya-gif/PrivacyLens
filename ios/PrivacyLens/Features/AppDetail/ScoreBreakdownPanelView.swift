// Features/AppDetail/ScoreBreakdownPanelView.swift
// Shows the full weighted breakdown of how a grade was computed.
// Appears as a section in AppDetailView, tappable to expand.
// Phase 23A — PrivacyLens

import SwiftUI

struct ScoreBreakdownDetail: Codable {
    let overallGrade: String
    let computedGrade: String?
    let overrideReason: String?
    let wasOverridden: Bool
    let modelVersion: String?
    let computedAt: String
    let arcs: ScoreArcsDetail
}

struct ScoreArcsDetail: Codable {
    let collection: ArcDetailPanel
    let sharing: ArcDetailPanel
    let clarity: ArcDetailPanel
}

struct ArcDetailPanel: Codable {
    let score: Int
    let weightPct: Int
    let label: String
    let description: String
    let topSignals: [ArcSignalDetail]
}

struct ArcSignalDetail: Codable, Identifiable {
    let signalKey: String
    let title: String
    let tier: String
    let penalty: Double
    let evidence: String?
    let source: String

    var id: String { signalKey }
}

struct ScoreBreakdownPanelView: View {
    let breakdown: ScoreBreakdownDetail
    @State private var expandedArc: String? = nil

    var body: some View {
        CardSection(title: "How this grade was calculated") {
            VStack(spacing: 0) {
                HStack {
                    Image(systemName: "info.circle")
                        .font(.system(size: 12))
                        .foregroundStyle(.secondary)
                    Text("Scored with Model \(breakdown.modelVersion ?? "v2.0") · \(formattedDate)")
                        .font(.system(size: 11))
                        .foregroundStyle(.secondary)
                    Spacer()
                    Link("Methodology ↗",
                         destination: URL(string: "https://privacylens.app/methodology")!)
                        .font(.system(size: 11))
                        .foregroundStyle(Color(hex: "#007AFF"))
                }
                .padding(DS.cardPadding)
                .padding(.bottom, 4)

                Divider()

                arcRow(breakdown.arcs.collection, arcKey: "collection",
                       color: DS.collectionColor)
                Divider().padding(.leading, DS.cardPadding)
                arcRow(breakdown.arcs.sharing, arcKey: "sharing",
                       color: DS.sharingColor)
                Divider().padding(.leading, DS.cardPadding)
                arcRow(breakdown.arcs.clarity, arcKey: "clarity",
                       color: DS.consistencyColor)

                Divider()
                HStack {
                    Text("Overall score")
                        .font(DS.captionFont.weight(.medium))
                    Spacer()
                    Text(calculationString)
                        .font(DS.monoFont)
                        .foregroundStyle(.secondary)
                    Text("= Grade \(breakdown.wasOverridden ? breakdown.computedGrade ?? breakdown.overallGrade : breakdown.overallGrade)")
                        .font(DS.captionFont.weight(.semibold))
                        .foregroundStyle(DS.gradeColor(
                            breakdown.wasOverridden
                                ? (breakdown.computedGrade ?? breakdown.overallGrade)
                                : breakdown.overallGrade
                        ))
                }
                .padding(DS.cardPadding)

                if breakdown.wasOverridden {
                    Divider()
                    HStack(alignment: .top, spacing: 8) {
                        Image(systemName: "arrow.down.circle.fill")
                            .font(.system(size: 13))
                            .foregroundStyle(Color(hex: "#FF3B30"))
                        VStack(alignment: .leading, spacing: 2) {
                            Text("Grade overridden to \(breakdown.overallGrade)")
                                .font(DS.captionFont.weight(.semibold))
                                .foregroundStyle(Color(hex: "#FF3B30"))
                            if let reason = breakdown.overrideReason {
                                Text(reason.components(separatedBy: ".").first ?? reason)
                                    .font(DS.captionFont)
                                    .foregroundStyle(.secondary)
                                    .lineSpacing(2)
                            }
                        }
                    }
                    .padding(DS.cardPadding)
                }
            }
        }
    }

    @ViewBuilder
    private func arcRow(_ arc: ArcDetailPanel, arcKey: String, color: Color) -> some View {
        let isExpanded = expandedArc == arcKey

        Button {
            withAnimation(.spring(duration: 0.25)) {
                expandedArc = isExpanded ? nil : arcKey
            }
        } label: {
            VStack(alignment: .leading, spacing: 0) {
                HStack(spacing: 12) {
                    ZStack {
                        Circle()
                            .stroke(color.opacity(0.15), lineWidth: 4)
                        Circle()
                            .trim(from: 0, to: Double(arc.score) / 100.0)
                            .stroke(color,
                                    style: StrokeStyle(lineWidth: 4, lineCap: .round))
                            .rotationEffect(.degrees(-90))
                        Text("\(arc.score)")
                            .font(.system(size: 12, weight: .bold))
                            .foregroundStyle(color)
                    }
                    .frame(width: 40, height: 40)

                    VStack(alignment: .leading, spacing: 2) {
                        HStack {
                            Text(arc.label)
                                .font(DS.bodyFont.weight(.medium))
                            Text("×\(arc.weightPct)%")
                                .font(.system(size: 10))
                                .foregroundStyle(.secondary)
                                .padding(.horizontal, 5)
                                .padding(.vertical, 1)
                                .background(Color(.tertiarySystemFill))
                                .clipShape(Capsule())
                        }
                        Text(arc.description)
                            .font(DS.captionFont)
                            .foregroundStyle(.secondary)
                            .lineLimit(isExpanded ? nil : 1)
                    }

                    Spacer()

                    Image(systemName: isExpanded ? "chevron.up" : "chevron.down")
                        .font(.system(size: 10, weight: .semibold))
                        .foregroundStyle(Color(.tertiaryLabel))
                }
                .padding(DS.cardPadding)

                if isExpanded && !arc.topSignals.isEmpty {
                    VStack(spacing: 0) {
                        ForEach(arc.topSignals) { signal in
                            Divider().padding(.leading, DS.cardPadding)
                            HStack(alignment: .top, spacing: 10) {
                                tierDot(signal.tier)
                                VStack(alignment: .leading, spacing: 3) {
                                    Text(signal.title)
                                        .font(DS.captionFont.weight(.medium))
                                    if let evidence = signal.evidence {
                                        Text(evidence)
                                            .font(.system(size: 11))
                                            .foregroundStyle(.secondary)
                                            .lineSpacing(2)
                                    }
                                    Text("Source: \(sourceName(signal.source))")
                                        .font(.system(size: 10))
                                        .foregroundStyle(Color(.tertiaryLabel))
                                }
                                Spacer()
                                Text("−\(Int(signal.penalty))pts")
                                    .font(DS.monoFont)
                                    .foregroundStyle(Color(hex: "#FF3B30"))
                            }
                            .padding(.horizontal, DS.cardPadding)
                            .padding(.vertical, 8)
                        }
                    }
                    .transition(.opacity.combined(with: .move(edge: .top)))
                }
            }
        }
        .buttonStyle(.plain)
    }

    @ViewBuilder
    private func tierDot(_ tier: String) -> some View {
        let color: Color = switch tier {
        case "critical": Color(hex: "#FF3B30")
        case "high":     Color(hex: "#FF9500")
        case "medium":   Color(hex: "#FFD60A")
        default:         Color(hex: "#34C759")
        }
        Circle().fill(color).frame(width: 8, height: 8).padding(.top, 4)
    }

    private func sourceName(_ source: String) -> String {
        switch source {
        case "policy_extraction":  return "Privacy policy"
        case "sdk_database":       return "Tracker database"
        case "nutrition_label":    return "App Store label"
        case "consistency_check":  return "Consistency checker"
        case "att_framework":      return "ATT framework"
        default:                   return "Signal database"
        }
    }

    private var calculationString: String {
        let c = breakdown.arcs.collection.score
        let s = breakdown.arcs.sharing.score
        let cl = breakdown.arcs.clarity.score
        return "(\(c)×40% + \(s)×40% + \(cl)×20%)"
    }

    private var formattedDate: String {
        guard let date = ISO8601DateFormatter().date(
            from: breakdown.computedAt
        ) else { return "" }
        return date.formatted(date: .abbreviated, time: .omitted)
    }
}
