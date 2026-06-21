import SwiftUI

struct HistoryView: View {
    @State private var viewModel = HistoryViewModel()

    var body: some View {
        NavigationStack {
            Group {
                if viewModel.isLoading && viewModel.apps.isEmpty {
                    ProgressView()
                } else if let error = viewModel.errorMessage, viewModel.apps.isEmpty {
                    ContentUnavailableView {
                        Label("Could not load", systemImage: "wifi.exclamationmark")
                    } description: {
                        Text(error)
                    } actions: {
                        Button("Retry") { Task { await viewModel.load() } }
                    }
                } else if viewModel.apps.isEmpty {
                    ContentUnavailableView {
                        Label("No history yet", systemImage: "clock")
                    } description: {
                        Text("Apps you analyze will appear here.")
                    }
                } else {
                    historyList
                }
            }
            .navigationTitle("History")
            .navigationBarTitleDisplayMode(.large)
            .task { await viewModel.load() }
            .refreshable { await viewModel.load() }
        }
    }

    private var historyList: some View {
        ScrollView {
            LazyVStack(spacing: DS.cardSpacing) {
                Text("\(viewModel.total) app\(viewModel.total == 1 ? "" : "s") analyzed")
                    .font(DS.captionFont)
                    .foregroundStyle(.secondary)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(.horizontal, DS.pagePadding)

                ForEach(viewModel.apps) { app in
                    HistoryAppRow(
                        app: app,
                        isReanalyzing: viewModel.reanalyzingBundleId == app.bundleId,
                        onReanalyze: { Task { await viewModel.reanalyze(bundleId: app.bundleId) } }
                    )
                    .padding(.horizontal, DS.pagePadding)
                }
            }
            .padding(.vertical, DS.cardSpacing)
        }
        .background(Color(.systemGroupedBackground))
    }
}

private struct HistoryAppRow: View {
    let app: AnalyzedAppSummary
    let isReanalyzing: Bool
    let onReanalyze: () -> Void

    var body: some View {
        HStack(spacing: 12) {
            NavigationLink {
                AppDetailView(app: appProfileStub)
            } label: {
                HStack(spacing: 12) {
                    if let iconUrl = app.iconUrl, let url = URL(string: iconUrl) {
                        AsyncImage(url: url) { image in
                            image.resizable().scaledToFill()
                        } placeholder: {
                            Color(.tertiarySystemFill)
                        }
                        .frame(width: 48, height: 48)
                        .clipShape(RoundedRectangle(cornerRadius: 12))
                    } else {
                        RoundedRectangle(cornerRadius: 12)
                            .fill(Color(.tertiarySystemFill))
                            .frame(width: 48, height: 48)
                    }

                    VStack(alignment: .leading, spacing: 4) {
                        Text(app.appName)
                            .font(DS.titleFont)
                            .foregroundStyle(.primary)
                        if let developer = app.developerName {
                            Text(developer)
                                .font(DS.captionFont)
                                .foregroundStyle(.secondary)
                        }
                        if let date = app.lastAnalyzedAt {
                            Text("Analyzed \(date.formatted(date: .abbreviated, time: .shortened))")
                                .font(.system(size: 11))
                                .foregroundStyle(.tertiary)
                        }
                    }
                }
            }
            .buttonStyle(.plain)

            Spacer(minLength: 8)

            Text(app.overallGrade ?? "?")
                .font(.title2.weight(.bold))
                .foregroundStyle(DS.gradeColor(app.overallGrade ?? "C"))
                .frame(width: 36)

            Button(action: onReanalyze) {
                if isReanalyzing {
                    ProgressView()
                        .controlSize(.small)
                } else {
                    Image(systemName: "arrow.clockwise")
                }
            }
            .buttonStyle(.bordered)
            .controlSize(.small)
            .disabled(isReanalyzing)
            .accessibilityLabel("Re-analyze")
        }
        .padding(DS.cardPadding)
        .background(Color(.secondarySystemGroupedBackground))
        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
    }

    private var appProfileStub: AppProfile {
        AppProfile(
            bundleId: app.bundleId,
            appName: app.appName,
            developerName: app.developerName,
            appStoreUrl: nil,
            iconUrl: app.iconUrl,
            category: app.category,
            privacyPolicyUrl: nil,
            lastAnalyzedAt: app.lastAnalyzedAt,
            riskScore: app.overallGrade.map { grade in
                RiskScore(
                    overallGrade: grade,
                    overallScore: app.overallScore ?? 0,
                    collectionScore: 0,
                    sharingScore: 0,
                    consistencyScore: 0,
                    highRiskSdks: 0,
                    sellsData: false,
                    verdict: nil,
                    criticalCount: nil,
                    highCount: nil,
                    mediumCount: nil,
                    infoCount: nil,
                    firedSignals: nil
                )
            },
            policySignals: nil,
            sdkMatches: nil,
            analyticsSdks: nil,
            discrepancies: nil,
            dataTypes: nil,
            scoreBreakdown: nil,
            analysisStatus: app.analysisStatus,
            jobId: nil
        )
    }
}
