import SwiftUI

struct ScoreMethodologyView: View {
    let score: RiskScore?
    let scoreBreakdown: ScoreBreakdown?

    var body: some View {
        CardSection(title: "How scores are calculated") {
            VStack(alignment: .leading, spacing: 0) {
                Text(
                    "PrivacyLens uses a signal-driven model. Detected threat signals add risk points to three arcs; each arc converts to a percentage where 100% is best."
                )
                .font(DS.captionFont)
                .foregroundStyle(.secondary)
                .padding(.horizontal, DS.cardPadding)
                .padding(.vertical, 10)

                Divider().padding(.leading, DS.cardPadding)

                MethodologyRow(
                    title: KpiMethodology.overallTitle,
                    summary: KpiMethodology.overallSummary,
                    formula: KpiMethodology.overallFormula,
                    maxRiskPoints: nil,
                    weight: nil,
                    dataSources: ["Weighted combination of the three arc scores"],
                    scoringRules: KpiMethodology.gradeThresholds,
                    appScore: score?.overallGrade,
                    appBreakdown: nil,
                    startsExpanded: false
                )

                ForEach(KpiMethodology.items) { item in
                    Divider().padding(.leading, DS.cardPadding)
                    MethodologyRow(
                        title: item.title,
                        summary: item.summary,
                        formula: item.formula,
                        maxRiskPoints: item.maxRiskPoints,
                        weight: item.weight,
                        dataSources: item.dataSources,
                        scoringRules: item.scoringRules,
                        appScore: appScore(for: item.id),
                        appBreakdown: appBreakdown(for: item.id)
                    )
                }
            }
        }
    }

    private func appScore(for id: String) -> String? {
        guard let score else { return nil }
        switch id {
        case "data_collected": return "\(Int(score.collectionScore * 100))%"
        case "sharing": return "\(Int(score.sharingScore * 100))%"
        case "transparency": return "\(Int(score.consistencyScore * 100))%"
        case "high_risk_trackers": return String(score.highRiskSdks)
        case "sells_data": return score.sellsData ? "Yes" : "No"
        default: return nil
        }
    }

    private func appBreakdown(for id: String) -> [ScoreBreakdownLine]? {
        guard let scoreBreakdown else { return nil }
        switch id {
        case "data_collected":
            return scoreBreakdown.collection.lines
        case "sharing":
            return scoreBreakdown.sharing.lines
        case "transparency":
            return scoreBreakdown.transparency.lines
        case "high_risk_trackers":
            return scoreBreakdown.sharing.lines.filter {
                $0.label.localizedCaseInsensitiveContains("ad sdk") ||
                $0.label.localizedCaseInsensitiveContains("fingerprint")
            }
        case "sells_data":
            return scoreBreakdown.sharing.lines.filter {
                $0.label.localizedCaseInsensitiveContains("sold")
            }
        default:
            return nil
        }
    }
}

private struct MethodologyRow: View {
    let title: String
    let summary: String
    let formula: String
    let maxRiskPoints: Int?
    let weight: String?
    let dataSources: [String]
    let scoringRules: [String]
    let appScore: String?
    let appBreakdown: [ScoreBreakdownLine]?
    var startsExpanded = false

    @State private var isExpanded: Bool

    init(
        title: String,
        summary: String,
        formula: String,
        maxRiskPoints: Int?,
        weight: String?,
        dataSources: [String],
        scoringRules: [String],
        appScore: String?,
        appBreakdown: [ScoreBreakdownLine]?,
        startsExpanded: Bool = false
    ) {
        self.title = title
        self.summary = summary
        self.formula = formula
        self.maxRiskPoints = maxRiskPoints
        self.weight = weight
        self.dataSources = dataSources
        self.scoringRules = scoringRules
        self.appScore = appScore
        self.appBreakdown = appBreakdown
        self.startsExpanded = startsExpanded
        _isExpanded = State(initialValue: startsExpanded)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            Button {
                withAnimation(.spring(duration: 0.25)) { isExpanded.toggle() }
            } label: {
                HStack(alignment: .top, spacing: 10) {
                    VStack(alignment: .leading, spacing: 4) {
                        HStack {
                            Text(title)
                                .font(DS.bodyFont.weight(.medium))
                                .foregroundStyle(.primary)
                            Spacer()
                            if let appScore {
                                Text(appScore)
                                    .font(DS.monoFont)
                                    .foregroundStyle(.secondary)
                            }
                        }
                        Text(summary)
                            .font(DS.captionFont)
                            .foregroundStyle(.secondary)
                            .multilineTextAlignment(.leading)
                    }
                    Image(systemName: isExpanded ? "chevron.up" : "chevron.down")
                        .font(.system(size: 11, weight: .semibold))
                        .foregroundStyle(Color(.tertiaryLabel))
                        .padding(.top, 4)
                }
                .padding(DS.cardPadding)
            }
            .buttonStyle(.plain)

            if isExpanded {
                VStack(alignment: .leading, spacing: 14) {
                    VStack(alignment: .leading, spacing: 6) {
                        Text("FORMULA")
                            .font(DS.captionFont)
                            .foregroundStyle(.secondary)
                        Text(formula)
                            .font(DS.monoFont)
                            .foregroundStyle(.primary)
                        if maxRiskPoints != nil || weight != nil {
                            Text([
                                maxRiskPoints.map { "Max risk points: \($0)" },
                                weight,
                            ].compactMap { $0 }.joined(separator: " · "))
                            .font(.system(size: 11))
                            .foregroundStyle(.tertiary)
                        }
                    }
                    .padding(10)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .background(Color(.tertiarySystemFill))
                    .clipShape(RoundedRectangle(cornerRadius: 8))

                    if let appBreakdown, !appBreakdown.isEmpty {
                        MethodologyListSection(title: "This app's risk points", items: appBreakdown.map {
                            "\($0.label) (+\(Int($0.points)) pts)"
                        })
                    }

                    MethodologyListSection(title: "Data sources", items: dataSources)
                    MethodologyListSection(title: "How points are assigned", items: scoringRules)
                }
                .padding(.horizontal, DS.cardPadding)
                .padding(.bottom, DS.cardPadding)
                .transition(.opacity.combined(with: .move(edge: .top)))
            }
        }
    }
}

private struct MethodologyListSection: View {
    let title: String
    let items: [String]

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(title.uppercased())
                .font(DS.captionFont)
                .foregroundStyle(.secondary)
            ForEach(items, id: \.self) { item in
                HStack(alignment: .top, spacing: 8) {
                    Circle()
                        .fill(Color.secondary.opacity(0.5))
                        .frame(width: 5, height: 5)
                        .padding(.top, 6)
                    Text(item)
                        .font(DS.captionFont)
                        .foregroundStyle(.secondary)
                }
            }
        }
    }
}
