import SwiftUI

struct AppDetailView: View {
    let app: AppProfile
    @State private var viewModel: AppDetailViewModel
    @State private var activeInsight: KpiInsight?
    @State private var store = StoreKitManager.shared
    @State private var showPaywall = false
    @State private var showRightsSheet = false
    @Environment(\.modelContext) private var modelContext

    init(app: AppProfile) {
        self.app = app
        self._viewModel = State(initialValue: AppDetailViewModel(app: app))
    }

    var body: some View {
        VerticalScrollContainer {
            VStack(spacing: DS.sectionSpacing) {
                appHeaderSection

                if viewModel.shouldShowGradeChangedBanner {
                    if let diff = viewModel.gradeDiff, diff.hasDiff {
                        GradeChangeDiffView(
                            diff: diff,
                            onDismiss: { viewModel.dismissGradeChangedBanner(modelContext: modelContext) }
                        )
                    } else {
                        GradeChangedBanner(
                            oldGrade: viewModel.previousGrade ?? "A",
                            newGrade: viewModel.riskScore?.overallGrade ?? "A",
                            reason: viewModel.riskScore?.overrideDescription,
                            onDismiss: { viewModel.dismissGradeChangedBanner(modelContext: modelContext) }
                        )
                    }
                }

                if let group = viewModel.signalGroup, !group.critical.isEmpty {
                    CriticalAlertStrip(signals: group.critical)
                }

                if let score = viewModel.riskScore, let verdict = score.verdict, !verdict.isEmpty {
                    VerdictBanner(verdict: verdict, grade: score.overallGrade)
                }

                heroSection

                if let score = viewModel.riskScore,
                   score.wasOverridden,
                   let reason = score.overrideDescription {
                    OverrideExplanationBanner(reason: reason)
                }

                if viewModel.riskScore == nil && !viewModel.isLoading {
                    offlineSection
                }

                if !viewModel.criticalFlags.isEmpty {
                    DiscrepancyBanner(flags: viewModel.criticalFlags)
                }

                if let error = viewModel.errorMessage, viewModel.riskScore != nil {
                    ErrorBanner(message: error)
                }

                if viewModel.scoreHistory.count >= 2 {
                    ScoreHistoryChartView(history: viewModel.scoreHistory)
                }

                arcBreakdownSection

                if let bd = viewModel.scoreBreakdownDetail {
                    ScoreBreakdownPanelView(breakdown: bd)
                }

                if !viewModel.evidenceItems.isEmpty {
                    EvidenceTrailView(items: viewModel.evidenceItems)
                }

                if viewModel.riskScore != nil {
                    ScoreMethodologyView(
                        score: viewModel.riskScore,
                        scoreBreakdown: viewModel.scoreBreakdown
                    )
                }

                if let group = viewModel.signalGroup, group.totalThreats > 0 || !group.info.isEmpty {
                    CardSection(title: "What we found") {
                        SignalTierView(group: group, isPremium: store.isPremium) {
                            showPaywall = true
                        }
                    }
                }

                if store.isFamilyPlan {
                    FamilySafetyView(signals: viewModel.familySignals)
                }

                if !viewModel.recommendations.isEmpty {
                    RecommendationsView(
                        recommendations: viewModel.recommendations,
                        isPremium: store.isPremium,
                        onUpgrade: { showPaywall = true }
                    )
                }

                if store.isPremium, let peer = viewModel.peerComparison {
                    PeerComparisonView(peer: peer)
                }

                if let vagueness = viewModel.vaguenessScore {
                    VaguenessScoreView(score: vagueness)
                }

                ChangeTimelineView(changes: viewModel.policyChanges)

                legalRightsSection

                dataTypesSection

                disclaimer
            }
            .frame(maxWidth: .infinity, alignment: .topLeading)
            .padding(.vertical, DS.sectionSpacing)
        }
        .ignoresSafeArea(.keyboard)
        .navigationTitle(app.appName)
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItem(placement: .topBarTrailing) {
                if viewModel.riskScore != nil {
                    Button {
                        Task { await viewModel.reanalyze() }
                    } label: {
                        if viewModel.isReanalyzing {
                            ProgressView()
                        } else {
                            Label("Re-analyze", systemImage: "arrow.clockwise")
                        }
                    }
                    .disabled(viewModel.isReanalyzing)
                } else {
                    Button {
                        Task { await viewModel.load() }
                    } label: {
                        if viewModel.isLoading {
                            ProgressView()
                        } else {
                            Label("Retry", systemImage: "arrow.clockwise")
                        }
                    }
                    .disabled(viewModel.isLoading)
                }
            }
        }
        .task {
            await viewModel.load()
            await viewModel.checkGradeChange(modelContext: modelContext)
            if store.isFamilyPlan {
                await viewModel.loadFamilySignals()
            }
        }
        .sheet(item: $activeInsight) { insight in
            KpiInsightSheet(insight: insight)
        }
        .sheet(isPresented: $showPaywall) {
            PaywallView(reason: "Upgrade to PrivacyLens Pro for full signal breakdown, recommendations, and peer comparison.")
        }
        .sheet(isPresented: $showRightsSheet) {
            AppRightsRequestSheet(bundleId: app.bundleId)
        }
    }

    @ViewBuilder
    private var arcBreakdownSection: some View {
        if let score = viewModel.riskScore {
            CardSection(title: "What this score means") {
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

    private var legalRightsSection: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text("YOUR LEGAL RIGHTS")
                .font(DS.captionFont)
                .foregroundStyle(.secondary)
                .padding(.horizontal, DS.pagePadding)

            Button {
                showRightsSheet = true
            } label: {
                Label("Create GDPR / CCPA request letter", systemImage: "doc.text.fill")
                    .font(DS.bodyFont.weight(.medium))
                    .frame(maxWidth: .infinity, alignment: .leading)
            }
            .buttonStyle(.plain)
            .padding(DS.cardPadding)
            .background(Color(.secondarySystemGroupedBackground))
            .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
            .padding(.horizontal, DS.pagePadding)
        }
    }

    private var dataTypesSection: some View {
        CardSection(title: "Data types collected") {
            if viewModel.dataTypes.isEmpty {
                Text("No data types disclosed on App Store label.")
                    .font(DS.bodyFont)
                    .foregroundStyle(.secondary)
                    .padding()
            } else {
                let columns = viewModel.dataTypes.chunked(into: 2)
                VStack(alignment: .leading, spacing: 12) {
                    ForEach(Array(columns.enumerated()), id: \.offset) { _, row in
                        HStack(spacing: 12) {
                            ForEach(row) { dataType in
                                DataTypeChip(dataType: dataType)
                                    .frame(maxWidth: .infinity, alignment: .leading)
                            }
                            if row.count == 1 {
                                Spacer(minLength: 0)
                            }
                        }
                    }
                }
                .padding(DS.cardPadding)
            }
        }
    }

    private var kpiInsights: [KpiKind: KpiInsight] {
        guard let score = viewModel.riskScore else { return [:] }
        return KpiInsightBuilder.build(
            score: score,
            policySignals: viewModel.policySignals,
            sdkMatches: viewModel.sdkMatches,
            analyticsSdks: viewModel.analyticsSdks,
            discrepancies: viewModel.discrepancies,
            dataTypes: viewModel.dataTypes,
            scoreBreakdown: viewModel.scoreBreakdown
        )
    }

    private var appHeaderSection: some View {
        HStack(spacing: 14) {
            AsyncImage(url: URL(string: app.iconUrl ?? "")) { image in
                image.resizable().aspectRatio(contentMode: .fill)
            } placeholder: {
                RoundedRectangle(cornerRadius: 14).fill(Color(.secondarySystemFill))
            }
            .frame(width: 64, height: 64)
            .clipShape(RoundedRectangle(cornerRadius: 14))

            VStack(alignment: .leading, spacing: 4) {
                Text(app.appName)
                    .font(DS.titleFont)
                if let developer = app.developerName {
                    Text(developer)
                        .font(DS.captionFont)
                        .foregroundStyle(.secondary)
                }
            }
            Spacer(minLength: 0)
        }
        .padding(.horizontal, DS.pagePadding)
    }

    private var offlineSection: some View {
        VStack(spacing: 16) {
            Image(systemName: "wifi.exclamationmark")
                .font(.system(size: 40))
                .foregroundStyle(.secondary)
            Text("Analysis unavailable")
                .font(DS.titleFont)
            Text(viewModel.errorMessage ?? "Could not load privacy data.")
                .font(DS.bodyFont)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
            Button("Retry") {
                Task { await viewModel.load() }
            }
            .buttonStyle(.borderedProminent)

            Text("Start the backend in Terminal: npm run dev:ios")
                .font(DS.captionFont)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
        }
        .padding(.horizontal, DS.pagePadding)
        .padding(.vertical, 24)
    }

    private var heroSection: some View {
        VStack(spacing: 20) {
            if let score = viewModel.riskScore {
                GradeRingView(score: score, size: 200)
                    .padding(.top, 8)

                Link(destination: URL(string: "https://privacylens.app/methodology")!) {
                    HStack(spacing: 4) {
                        Image(systemName: "questionmark.circle")
                            .font(.system(size: 11))
                        Text("How is this grade calculated?")
                            .font(.system(size: 11))
                    }
                    .foregroundStyle(Color(hex: "#007AFF"))
                }
                .padding(.top, 4)

                DataFreshnessView(
                    computedAt: viewModel.riskScore?.computedAt.flatMap {
                        ISO8601DateFormatter().date(from: $0)
                    }
                )
            } else if viewModel.isLoading {
                ProgressView("Analyzing privacy profile…")
                    .padding(60)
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

                    if let calculation = insight.calculation {
                        VStack(alignment: .leading, spacing: 12) {
                            Text("HOW THIS SCORE WAS CALCULATED")
                                .font(DS.captionFont)
                                .foregroundStyle(.secondary)
                            Text(calculation.formula)
                                .font(DS.monoFont)
                                .foregroundStyle(.primary)
                            ForEach(calculation.lines) { line in
                                HStack(alignment: .top) {
                                    Text(line.label)
                                        .font(DS.bodyFont)
                                        .foregroundStyle(.secondary)
                                    Spacer(minLength: 12)
                                    Text("+\(Int(line.points)) pts")
                                        .font(DS.monoFont)
                                }
                            }
                            Divider()
                            HStack {
                                Text("Total risk points")
                                    .font(DS.captionFont)
                                    .foregroundStyle(.secondary)
                                Spacer()
                                Text("\(Int(calculation.riskPoints)) / \(Int(calculation.maxRiskPoints))")
                                    .font(DS.monoFont)
                            }
                            HStack {
                                Text("Resulting score")
                                    .font(DS.bodyFont.weight(.medium))
                                Spacer()
                                Text("\(calculation.scorePercent)%")
                                    .font(DS.monoFont.weight(.semibold))
                            }
                        }
                        .padding(DS.cardPadding)
                        .background(Color(.tertiarySystemGroupedBackground))
                        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
                    }

                    if let sdkList = insight.informationalSdkList, !sdkList.items.isEmpty {
                        VStack(alignment: .leading, spacing: 10) {
                            Text(sdkList.title.uppercased())
                                .font(DS.captionFont)
                                .foregroundStyle(.secondary)
                            ForEach(sdkList.items, id: \.self) { item in
                                HStack(alignment: .top, spacing: 8) {
                                    Circle()
                                        .fill(Color(hex: "#34C759"))
                                        .frame(width: 6, height: 6)
                                        .padding(.top, 6)
                                    Text(item)
                                        .font(DS.bodyFont)
                                        .foregroundStyle(.secondary)
                                }
                            }
                            if let footnote = sdkList.footnote {
                                Text(footnote)
                                    .font(DS.captionFont)
                                    .foregroundStyle(.tertiary)
                            }
                        }
                        .padding(DS.cardPadding)
                        .background(Color(hex: "#34C759").opacity(0.08))
                        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
                    }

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

private extension Array {
    func chunked(into size: Int) -> [[Element]] {
        guard size > 0, !isEmpty else { return isEmpty ? [] : [self] }
        var result: [[Element]] = []
        var index = startIndex
        while index < endIndex {
            let end = self.index(index, offsetBy: size, limitedBy: endIndex) ?? endIndex
            result.append(Array(self[index..<end]))
            index = end
        }
        return result
    }
}
