import SwiftUI

struct AppDetailView: View {
    let app: AppProfile
    @State private var viewModel: AppDetailViewModel
    @State private var activeInsight: KpiInsight?

    init(app: AppProfile) {
        self.app = app
        self._viewModel = State(initialValue: AppDetailViewModel(app: app))
    }

    var body: some View {
        ScrollView {
            VStack(spacing: DS.sectionSpacing) {
                heroSection

                if !viewModel.criticalFlags.isEmpty {
                    DiscrepancyBanner(flags: viewModel.criticalFlags)
                }

                if let error = viewModel.errorMessage {
                    ErrorBanner(message: error)
                }

                ScoreHistoryChartView(history: viewModel.scoreHistory)

                arcBreakdownSection
                trackersSection
                policySection
                dataTypesSection

                disclaimer
            }
            .padding(.vertical, DS.sectionSpacing)
        }
        .background(Color(.systemGroupedBackground))
        .navigationTitle(app.appName)
        .navigationBarTitleDisplayMode(.inline)
        .task { await viewModel.load() }
        .sheet(item: $activeInsight) { insight in
            KpiInsightSheet(insight: insight)
        }
    }

    private var kpiInsights: [KpiKind: KpiInsight] {
        guard let score = viewModel.riskScore else { return [:] }
        return KpiInsightBuilder.build(
            score: score,
            policySignals: viewModel.policySignals,
            sdkMatches: viewModel.sdkMatches,
            discrepancies: viewModel.discrepancies,
            dataTypes: viewModel.dataTypes
        )
    }

    private var heroSection: some View {
        VStack(spacing: 20) {
            if let score = viewModel.riskScore {
                GradeRingView(score: score, size: 200)
                    .padding(.top, 8)
                Text(verdictText(score))
                    .font(DS.bodyFont)
                    .foregroundStyle(.secondary)
                    .multilineTextAlignment(.center)
                    .padding(.horizontal, 32)
            } else if viewModel.isLoading {
                ProgressView().padding(60)
            }
        }
    }

    private var arcBreakdownSection: some View {
        CardSection(title: "What this score means") {
            if let score = viewModel.riskScore {
                ArcRow(
                    label: "Data collected",
                    value: score.collectionScore,
                    color: DS.collectionColor,
                    description: collectionDescription(score),
                    onInfo: { activeInsight = kpiInsights[.dataCollected] }
                )
                Divider().padding(.leading, 16)
                ArcRow(
                    label: "Shared with others",
                    value: score.sharingScore,
                    color: DS.sharingColor,
                    description: sharingDescription(score),
                    onInfo: { activeInsight = kpiInsights[.sharing] }
                )
                Divider().padding(.leading, 16)
                ArcRow(
                    label: "Policy transparency",
                    value: score.consistencyScore,
                    color: DS.consistencyColor,
                    description: consistencyDescription(score),
                    onInfo: { activeInsight = kpiInsights[.transparency] }
                )
                Divider().padding(.leading, 16)
                MetricRow(
                    label: "High-risk trackers",
                    value: String(score.highRiskSdks),
                    description: score.highRiskSdks == 0
                        ? "No high-risk trackers matched"
                        : "\(score.highRiskSdks) advertising or fingerprinting SDK\(score.highRiskSdks == 1 ? "" : "s")",
                    isRisk: score.highRiskSdks > 0,
                    onInfo: { activeInsight = kpiInsights[.highRiskTrackers] }
                )
                Divider().padding(.leading, 16)
                MetricRow(
                    label: "Sells data",
                    value: score.sellsData ? "Yes" : "No",
                    description: score.sellsData
                        ? "Policy discloses data sale"
                        : "No sale language found in policy",
                    isRisk: score.sellsData,
                    onInfo: { activeInsight = kpiInsights[.sellsData] }
                )
            }
        }
    }

    private var trackersSection: some View {
        CardSection(title: "Third-party trackers") {
            if viewModel.sdkMatches.isEmpty {
                Text("No known trackers detected in declared SDK list.")
                    .font(DS.bodyFont).foregroundStyle(.secondary).padding()
            } else {
                ForEach(viewModel.sdkMatches) { sdk in
                    TrackerRow(sdk: sdk)
                    if sdk.id != viewModel.sdkMatches.last?.id {
                        Divider().padding(.leading, 16)
                    }
                }
            }
        }
    }

    private var policySection: some View {
        CardSection(title: "Privacy policy signals") {
            if let signals = viewModel.policySignals {
                PolicySignalRow(label: "Sells your data", isRisk: signals.sellsData == true,
                                value: signals.sellsData == true ? "Yes" : "No")
                Divider().padding(.leading, 16)
                PolicySignalRow(label: "Data retention",
                                isRisk: signals.retentionPeriod == "indefinitely",
                                value: signals.retentionPeriod ?? "Not stated")
                Divider().padding(.leading, 16)
                PolicySignalRow(label: "Opt-out available", isRisk: signals.hasOptOut != true,
                                value: signals.hasOptOut == true ? "Yes" : "No")
                Divider().padding(.leading, 16)
                PolicySignalRow(label: "International transfers",
                                isRisk: signals.transfersInternationally == true,
                                value: signals.transfersInternationally == true ? "Yes" : "No")

                if let flags = signals.redFlags, !flags.isEmpty {
                    Divider().padding(.leading, 16)
                    VStack(alignment: .leading, spacing: 8) {
                        Text("Red flags").font(DS.captionFont).foregroundStyle(.secondary)
                            .padding(.leading, 16).padding(.top, 8)
                        ForEach(flags, id: \.self) { flag in
                            Label(flag, systemImage: "exclamationmark.triangle.fill")
                                .font(DS.captionFont).foregroundStyle(DS.gradeColor("F"))
                                .padding(.horizontal, 16).padding(.vertical, 4)
                        }
                    }
                }
            }
        }
    }

    private var dataTypesSection: some View {
        CardSection(title: "Data types collected") {
            if viewModel.dataTypes.isEmpty {
                Text("No data types disclosed on App Store label.")
                    .font(DS.bodyFont).foregroundStyle(.secondary).padding()
            } else {
                LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 12) {
                    ForEach(viewModel.dataTypes) { dataType in
                        DataTypeChip(dataType: dataType)
                    }
                }
                .padding(DS.cardPadding)
            }
        }
    }

    private var disclaimer: some View {
        Text("Based on publicly declared information. Actual data practices may differ.")
            .font(DS.captionFont)
            .foregroundStyle(.secondary)
            .multilineTextAlignment(.center)
            .padding(.horizontal, DS.pagePadding)
    }

    private func verdictText(_ score: RiskScore) -> String {
        switch score.overallGrade {
        case "A": return "This app respects your privacy. Minimal data collected, no known trackers."
        case "B": return "Good privacy practices with minor concerns. Generally safe to use."
        case "C": return "Mixed privacy signals. Review what data this app collects before continuing."
        case "D": return "Several privacy concerns. This app collects significant data and shares it widely."
        default:  return "Serious privacy risks. This app sells your data or has major policy inconsistencies."
        }
    }

    private func collectionDescription(_ score: RiskScore) -> String {
        score.collectionScore > 0.7 ? "Collects minimal personal data" :
        score.collectionScore > 0.4 ? "Collects moderate personal data" :
        "Collects extensive personal data including sensitive types"
    }

    private func sharingDescription(_ score: RiskScore) -> String {
        score.highRiskSdks == 0 ? "No high-risk third-party trackers detected" :
        "\(score.highRiskSdks) high-risk tracker\(score.highRiskSdks == 1 ? "" : "s") share your data with ad networks"
    }

    private func consistencyDescription(_ score: RiskScore) -> String {
        score.consistencyScore > 0.7 ? "Nutrition label and privacy policy are consistent" :
        "Discrepancies detected between App Store label and privacy policy"
    }
}

struct CardSection<Content: View>: View {
    let title: String
    @ViewBuilder let content: Content

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            Text(title.uppercased())
                .font(DS.captionFont).foregroundStyle(.secondary)
                .padding(.horizontal, DS.pagePadding).padding(.bottom, 6)
            VStack(spacing: 0) { content }
                .background(Color(.secondarySystemGroupedBackground))
                .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
                .padding(.horizontal, DS.pagePadding)
        }
    }
}

struct ArcRow: View {
    let label: String
    let value: Double
    let color: Color
    let description: String
    let onInfo: () -> Void

    var body: some View {
        HStack(spacing: 12) {
            Circle().fill(color).frame(width: 10, height: 10)
            VStack(alignment: .leading, spacing: 2) {
                HStack(spacing: 6) {
                    Text(label).font(DS.titleFont)
                    Button(action: onInfo) {
                        Image(systemName: "info.circle")
                            .font(.caption)
                            .foregroundStyle(.secondary)
                    }
                    .buttonStyle(.plain)
                    .accessibilityLabel("More about \(label)")
                }
                Text(description).font(DS.captionFont).foregroundStyle(.secondary)
            }
            Spacer()
            Text("\(Int(value * 100))%")
                .font(DS.monoFont).foregroundStyle(.secondary)
        }
        .padding(DS.cardPadding)
    }
}

struct MetricRow: View {
    let label: String
    let value: String
    let description: String
    let isRisk: Bool
    let onInfo: () -> Void

    var body: some View {
        HStack(spacing: 12) {
            VStack(alignment: .leading, spacing: 2) {
                HStack(spacing: 6) {
                    Text(label).font(DS.titleFont)
                    Button(action: onInfo) {
                        Image(systemName: "info.circle")
                            .font(.caption)
                            .foregroundStyle(.secondary)
                    }
                    .buttonStyle(.plain)
                    .accessibilityLabel("More about \(label)")
                }
                Text(description).font(DS.captionFont).foregroundStyle(.secondary)
            }
            Spacer()
            Text(value)
                .font(DS.monoFont)
                .foregroundStyle(isRisk ? DS.gradeColor("F") : .secondary)
        }
        .padding(DS.cardPadding)
    }
}

struct KpiInsightSheet: View {
    let insight: KpiInsight
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 20) {
                    Text(insight.summary)
                        .font(DS.bodyFont)
                        .foregroundStyle(.secondary)

                    VStack(alignment: .leading, spacing: 10) {
                        ForEach(insight.bullets, id: \.self) { bullet in
                            HStack(alignment: .top, spacing: 8) {
                                Circle()
                                    .fill(Color.secondary.opacity(0.5))
                                    .frame(width: 6, height: 6)
                                    .padding(.top, 6)
                                Text(bullet)
                                    .font(DS.bodyFont)
                                    .foregroundStyle(.secondary)
                            }
                        }
                    }

                    VStack(alignment: .leading, spacing: 12) {
                        Text("FOR THIS APP")
                            .font(DS.captionFont)
                            .foregroundStyle(.secondary)
                        ForEach(insight.details) { detail in
                            HStack(alignment: .top) {
                                Text(detail.label)
                                    .font(DS.captionFont)
                                    .foregroundStyle(.secondary)
                                Spacer(minLength: 12)
                                Text(detail.value)
                                    .font(DS.bodyFont.weight(.medium))
                                    .multilineTextAlignment(.trailing)
                            }
                        }
                    }
                    .padding(DS.cardPadding)
                    .background(Color(.tertiarySystemGroupedBackground))
                    .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
                }
                .padding(DS.pagePadding)
            }
            .navigationTitle(insight.title)
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button("Done") { dismiss() }
                }
            }
        }
    }
}

struct TrackerRow: View {
    let sdk: SdkMatch

    var body: some View {
        HStack {
            VStack(alignment: .leading, spacing: 2) {
                Text(sdk.sdkName ?? "Unknown").font(DS.titleFont)
                Text(sdk.trackerCategory ?? "").font(DS.captionFont).foregroundStyle(.secondary)
            }
            Spacer()
            Text((sdk.riskLevel ?? "low").uppercased())
                .font(DS.captionFont.weight(.semibold))
                .foregroundStyle(riskColor(sdk.riskLevel))
        }
        .padding(DS.cardPadding)
    }

    private func riskColor(_ level: String?) -> Color {
        switch level {
        case "high": return DS.gradeColor("F")
        case "medium": return DS.gradeColor("C")
        default: return DS.gradeColor("A")
        }
    }
}

struct PolicySignalRow: View {
    let label: String
    let isRisk: Bool
    let value: String

    var body: some View {
        HStack {
            Text(label).font(DS.bodyFont)
            Spacer()
            Text(value)
                .font(DS.bodyFont.weight(.medium))
                .foregroundStyle(isRisk ? DS.gradeColor("F") : .primary)
        }
        .padding(DS.cardPadding)
    }
}

struct DataTypeChip: View {
    let dataType: DataTypeItem

    var body: some View {
        HStack {
            Text(dataType.name).font(DS.captionFont)
            if dataType.linked {
                Image(systemName: "link").font(.caption2).foregroundStyle(.secondary)
            }
        }
        .padding(.horizontal, 10).padding(.vertical, 6)
        .background(Color(.tertiarySystemFill))
        .clipShape(Capsule())
    }
}

struct DiscrepancyBanner: View {
    let flags: [Discrepancy]

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Label("Privacy inconsistencies detected", systemImage: "exclamationmark.triangle.fill")
                .font(DS.titleFont).foregroundStyle(DS.gradeColor("F"))
            ForEach(flags) { flag in
                Text(flag.description ?? "").font(DS.captionFont).foregroundStyle(.secondary)
            }
        }
        .padding(DS.cardPadding)
        .background(DS.gradeColor("F").opacity(0.1))
        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
        .padding(.horizontal, DS.pagePadding)
    }
}

struct ErrorBanner: View {
    let message: String

    var body: some View {
        Label(message, systemImage: "wifi.exclamationmark")
            .font(DS.captionFont)
            .foregroundStyle(.secondary)
            .padding(DS.cardPadding)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(Color(.tertiarySystemFill))
            .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
            .padding(.horizontal, DS.pagePadding)
    }
}
