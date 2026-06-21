import SwiftUI
import SwiftData

struct AppListView: View {
    @Environment(\.modelContext) private var modelContext
    @Query(sort: \WatchedApp.addedAt, order: .reverse) private var watchedApps: [WatchedApp]
    @State private var viewModel = AppListViewModel()
    @State private var store = StoreKitManager.shared
    @State private var showSearch = false
    @State private var showPaywall = false
    @State private var paywallReason = ""

    var body: some View {
        NavigationStack {
            Group {
                if watchedApps.isEmpty {
                    emptyState
                } else if viewModel.isLoading && viewModel.apps.isEmpty {
                    ProgressView()
                } else {
                    appList
                }
            }
            .navigationTitle("PrivacyLens")
            .navigationBarTitleDisplayMode(.large)
            .toolbar {
                ToolbarItem(placement: .primaryAction) {
                    Button {
                        if UsageTracker.shared.canAddToWatchlist(
                            currentCount: watchedApps.count,
                            isPremium: store.isPremium
                        ) {
                            showSearch = true
                        } else {
                            paywallReason =
                                "Free plan supports up to \(FreemiumConfig.freeWatchlistLimit) watched apps."
                            showPaywall = true
                        }
                    } label: {
                        Image(systemName: "plus")
                            .fontWeight(.semibold)
                    }
                }
            }
            .navigationDestination(isPresented: $showSearch) {
                SearchView()
            }
            .sheet(isPresented: $showPaywall) {
                PaywallView(reason: paywallReason)
            }
            .task(id: watchedApps.map(\.bundleId)) {
                await viewModel.loadProfiles(for: watchedApps, modelContext: modelContext, isPremium: store.isPremium)
            }
            .refreshable {
                await viewModel.loadProfiles(for: watchedApps, modelContext: modelContext, isPremium: store.isPremium)
            }
        }
    }

    private var appList: some View {
        ScrollView {
            LazyVStack(spacing: DS.cardSpacing) {
                if !viewModel.apps.isEmpty {
                    SummaryBannerView(apps: viewModel.apps)
                        .padding(.horizontal, DS.pagePadding)
                }

                if let health = viewModel.healthScore {
                    HealthScoreCard(health: health, isBlurred: !store.isPremium)
                        .onTapGesture {
                            if !store.isPremium {
                                paywallReason = "Upgrade to PrivacyLens Pro for your full privacy health score."
                                showPaywall = true
                            }
                        }
                }

                ForEach(viewModel.apps) { app in
                    NavigationLink(destination: AppDetailView(app: app)) {
                        AppRowCard(app: app)
                    }
                    .buttonStyle(.plain)
                }
            }
            .padding(.vertical, DS.cardSpacing)
        }
        .background(Color(.systemGroupedBackground))
    }

    private var emptyState: some View {
        VStack(spacing: 16) {
            Image(systemName: "shield.lefthalf.filled")
                .font(.system(size: 64))
                .foregroundStyle(.secondary)
            Text("No apps analysed yet")
                .font(DS.heroFont)
            Text("Tap + to search any App Store app and see its privacy score.")
                .font(DS.bodyFont)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
                .padding(.horizontal, 40)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Color(.systemGroupedBackground))
    }
}

struct SummaryBannerView: View {
    let apps: [AppProfile]

    private var averageGrade: String {
        let grades = apps.compactMap { $0.riskScore?.overallGrade }
        guard !grades.isEmpty else { return "—" }
        let scores = grades.map { gradeToScore($0) }
        let avg = scores.reduce(0, +) / Double(scores.count)
        return scoreToGrade(avg)
    }

    var body: some View {
        HStack {
            VStack(alignment: .leading, spacing: 4) {
                Text("Your watchlist")
                    .font(DS.captionFont)
                    .foregroundStyle(.secondary)
                Text("\(apps.count) app\(apps.count == 1 ? "" : "s")")
                    .font(DS.titleFont)
            }
            Spacer()
            Text(averageGrade)
                .font(.system(size: 36, weight: .bold))
                .foregroundStyle(DS.gradeColor(averageGrade))
        }
        .padding(DS.cardPadding)
        .background(Color(.secondarySystemGroupedBackground))
        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
    }

    private func gradeToScore(_ g: String) -> Double {
        switch g { case "A": 1.0; case "B": 0.75; case "C": 0.5; case "D": 0.25; default: 0.0 }
    }

    private func scoreToGrade(_ s: Double) -> String {
        if s >= 0.875 { "A" } else if s >= 0.625 { "B" } else if s >= 0.375 { "C" } else if s >= 0.125 { "D" } else { "F" }
    }
}

struct AppRowCard: View {
    let app: AppProfile

    var body: some View {
        HStack(spacing: 14) {
            AsyncImage(url: URL(string: app.iconUrl ?? "")) { img in
                img.resizable().aspectRatio(contentMode: .fill)
            } placeholder: {
                RoundedRectangle(cornerRadius: 12).fill(Color(.secondarySystemFill))
            }
            .frame(width: 56, height: 56)
            .clipShape(RoundedRectangle(cornerRadius: 12))

            VStack(alignment: .leading, spacing: 3) {
                Text(app.appName).font(DS.titleFont).foregroundStyle(.primary)
                Text(app.developerName ?? "").font(DS.captionFont).foregroundStyle(.secondary)
                if let score = app.riskScore { riskPill(score) }
            }

            Spacer()

            if let score = app.riskScore {
                GradeRingView(score: score, size: 44)
            }

            Image(systemName: "chevron.right")
                .font(.system(size: 13, weight: .semibold))
                .foregroundStyle(Color(.tertiaryLabel))
        }
        .padding(DS.cardPadding)
        .background(Color(.secondarySystemGroupedBackground))
        .clipShape(RoundedRectangle(cornerRadius: DS.cardRadius))
        .padding(.horizontal, DS.pagePadding)
    }

    @ViewBuilder
    private func riskPill(_ score: RiskScore) -> some View {
        if score.sellsData {
            Label("Sells your data", systemImage: "exclamationmark.triangle.fill")
                .font(DS.captionFont.weight(.medium))
                .foregroundStyle(.white)
                .padding(.horizontal, 8).padding(.vertical, 3)
                .background(DS.gradeColor("F"))
                .clipShape(Capsule())
        } else if score.highRiskSdks > 0 {
            Label("\(score.highRiskSdks) high-risk trackers", systemImage: "antenna.radiowaves.left.and.right")
                .font(DS.captionFont)
                .foregroundStyle(DS.gradeColor("D"))
        }
    }
}
