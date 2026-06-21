import SwiftUI

struct SignalTierView: View {
    let group: SignalGroup
    var isPremium: Bool = true
    var onUpgrade: (() -> Void)?

    private var gatedGroup: SignalGroup {
        guard !isPremium else { return group }
        let allSignals = group.critical + group.high + group.medium + group.info
        let topThree = Array(allSignals.prefix(3))
        return SignalGroup(
            critical: topThree.filter { $0.tier == .critical },
            high: topThree.filter { $0.tier == .high },
            medium: topThree.filter { $0.tier == .medium },
            info: topThree.filter { $0.tier == .info }
        )
    }

    var body: some View {
        VStack(spacing: DS.cardSpacing) {
            if !gatedGroup.critical.isEmpty {
                TierSection(
                    title: "Critical",
                    signals: gatedGroup.critical,
                    accentColor: Color(hex: "#FF3B30"),
                    icon: "exclamationmark.triangle.fill"
                )
            }
            if !gatedGroup.high.isEmpty {
                TierSection(
                    title: "High concern",
                    signals: gatedGroup.high,
                    accentColor: Color(hex: "#FF9500"),
                    icon: "exclamationmark.circle.fill"
                )
            }
            if !gatedGroup.medium.isEmpty {
                TierSection(
                    title: "Worth reviewing",
                    signals: gatedGroup.medium,
                    accentColor: Color(hex: "#FFD60A"),
                    icon: "info.circle.fill"
                )
            }
            if !gatedGroup.info.isEmpty {
                TierSection(
                    title: "Informational",
                    signals: gatedGroup.info,
                    accentColor: Color(hex: "#34C759"),
                    icon: "checkmark.circle.fill"
                )
            }
            if !isPremium, group.totalThreats + group.info.count > 3, let onUpgrade {
                Button("See all \(group.totalThreats) signals — Upgrade to Pro") {
                    onUpgrade()
                }
                .font(DS.captionFont.weight(.medium))
                .foregroundStyle(Color(hex: "#007AFF"))
                .padding(.horizontal, DS.pagePadding)
            }
        }
    }
}

struct TierSection: View {
    let title: String
    let signals: [ThreatSignal]
    let accentColor: Color
    let icon: String

    @State private var isExpanded = true

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            Button {
                withAnimation(.spring(duration: 0.3)) {
                    isExpanded.toggle()
                }
            } label: {
                HStack(spacing: 10) {
                    Image(systemName: icon)
                        .foregroundStyle(accentColor)
                        .font(.system(size: 16))

                    Text(title.uppercased())
                        .font(DS.captionFont.weight(.semibold))
                        .foregroundStyle(.primary)

                    Spacer()

                    Text("\(signals.count)")
                        .font(DS.captionFont.weight(.semibold))
                        .foregroundStyle(accentColor)
                        .padding(.horizontal, 8)
                        .padding(.vertical, 2)
                        .background(accentColor.opacity(0.12))
                        .clipShape(Capsule())

                    Image(systemName: isExpanded ? "chevron.up" : "chevron.down")
                        .font(.system(size: 11, weight: .semibold))
                        .foregroundStyle(Color(.tertiaryLabel))
                }
                .padding(.horizontal, DS.pagePadding)
                .padding(.vertical, 10)
            }
            .buttonStyle(.plain)

            if isExpanded {
                VStack(spacing: 0) {
                    ForEach(signals) { signal in
                        SignalRow(signal: signal, accentColor: accentColor)
                        if signal.id != signals.last?.id {
                            Divider().padding(.leading, 56)
                        }
                    }
                }
                .background(Color(.secondarySystemGroupedBackground))
                .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
                .padding(.horizontal, DS.pagePadding)
                .transition(.opacity.combined(with: .move(edge: .top)))
            }
        }
    }
}

struct SignalRow: View {
    let signal: ThreatSignal
    let accentColor: Color
    @State private var showDetail = false

    var body: some View {
        Button {
            showDetail.toggle()
        } label: {
            VStack(alignment: .leading, spacing: 0) {
                HStack(spacing: 12) {
                    ZStack {
                        RoundedRectangle(cornerRadius: 8)
                            .fill(accentColor.opacity(0.12))
                            .frame(width: 36, height: 36)
                        Image(systemName: sourceIcon(signal.source))
                            .font(.system(size: 15))
                            .foregroundStyle(accentColor)
                    }

                    VStack(alignment: .leading, spacing: 3) {
                        Text(signal.title)
                            .font(DS.bodyFont.weight(.medium))
                            .foregroundStyle(.primary)
                            .multilineTextAlignment(.leading)

                        Text(sourceName(signal.source))
                            .font(DS.captionFont)
                            .foregroundStyle(.secondary)
                    }

                    Spacer()

                    Image(systemName: showDetail ? "chevron.up" : "chevron.down")
                        .font(.system(size: 11, weight: .semibold))
                        .foregroundStyle(Color(.tertiaryLabel))
                }
                .padding(DS.cardPadding)

                if showDetail {
                    VStack(alignment: .leading, spacing: 8) {
                        Text(signal.description)
                            .font(DS.captionFont)
                            .foregroundStyle(.secondary)
                            .lineSpacing(3)

                        if let evidence = signal.evidence {
                            HStack(alignment: .top, spacing: 6) {
                                Image(systemName: "quote.opening")
                                    .font(.system(size: 10))
                                    .foregroundStyle(.tertiary)
                                Text(evidence)
                                    .font(DS.monoFont)
                                    .foregroundStyle(.secondary)
                            }
                            .padding(10)
                            .background(Color(.tertiarySystemFill))
                            .clipShape(RoundedRectangle(cornerRadius: 8))
                        }
                    }
                    .padding(.horizontal, DS.cardPadding)
                    .padding(.bottom, DS.cardPadding)
                    .transition(.opacity.combined(with: .move(edge: .top)))
                }
            }
        }
        .buttonStyle(.plain)
        .animation(.spring(duration: 0.25), value: showDetail)
    }

    private func sourceIcon(_ source: String) -> String {
        switch source {
        case "policy_extraction":   return "doc.text.magnifyingglass"
        case "sdk_database":        return "antenna.radiowaves.left.and.right"
        case "nutrition_label":     return "tag.fill"
        case "consistency_check":   return "arrow.left.arrow.right"
        case "att_framework":       return "hand.raised.fill"
        default:                    return "exclamationmark.circle"
        }
    }

    private func sourceName(_ source: String) -> String {
        switch source {
        case "policy_extraction":   return "Privacy policy"
        case "sdk_database":        return "Tracker database"
        case "nutrition_label":     return "App Store label"
        case "consistency_check":   return "Consistency check"
        case "att_framework":       return "ATT framework"
        default:                    return "Signal"
        }
    }
}

struct CriticalAlertStrip: View {
    let signals: [ThreatSignal]

    var body: some View {
        HStack(alignment: .top, spacing: 10) {
            Image(systemName: "exclamationmark.triangle.fill")
                .foregroundStyle(Color(hex: "#FF3B30"))
                .font(.system(size: 16))

            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: 8) {
                    ForEach(signals) { signal in
                        Text(signal.title)
                            .font(DS.captionFont.weight(.semibold))
                            .foregroundStyle(Color(hex: "#FF3B30"))
                            .padding(.horizontal, 10)
                            .padding(.vertical, 5)
                            .background(Color(hex: "#FF3B30").opacity(0.12))
                            .clipShape(Capsule())
                    }
                }
            }
        }
        .padding(DS.cardPadding)
        .background(Color(hex: "#FF3B30").opacity(0.08))
        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
        .padding(.horizontal, DS.pagePadding)
    }
}
