import SwiftUI
import SwiftData

struct SearchView: View {
    @Environment(\.modelContext) private var modelContext
    @Environment(\.dismiss) private var dismiss
    @State private var viewModel = SearchViewModel()
    @State private var store = StoreKitManager.shared
    @State private var selectedProfile: AppProfile?
    @State private var showPaywall = false
    @State private var paywallReason = ""

    var body: some View {
        List {
            if !store.isPremium {
                freeUsageBanner
            }

            if viewModel.isSearching {
                HStack { Spacer(); ProgressView(); Spacer() }
            } else if let error = viewModel.errorMessage {
                Text(error).foregroundStyle(.red).font(DS.captionFont)
            }

            ForEach(viewModel.results) { result in
                Button {
                    Task { await addApp(result) }
                } label: {
                    HStack(spacing: 12) {
                        AsyncImage(url: URL(string: result.iconUrl ?? "")) { img in
                            img.resizable().aspectRatio(contentMode: .fill)
                        } placeholder: {
                            RoundedRectangle(cornerRadius: 10).fill(Color(.secondarySystemFill))
                        }
                        .frame(width: 44, height: 44)
                        .clipShape(RoundedRectangle(cornerRadius: 10))

                        VStack(alignment: .leading) {
                            Text(result.appName).font(DS.titleFont).foregroundStyle(.primary)
                            Text(result.developerName ?? "").font(DS.captionFont).foregroundStyle(.secondary)
                        }
                        Spacer()
                        if viewModel.isAnalyzing {
                            ProgressView()
                        } else {
                            Image(systemName: "plus.circle.fill")
                                .foregroundStyle(.tint)
                        }
                    }
                }
                .disabled(viewModel.isAnalyzing)
            }
        }
        .navigationTitle("Search Apps")
        .navigationBarTitleDisplayMode(.inline)
        .searchable(text: $viewModel.query, prompt: "App Store search")
        .onSubmit(of: .search) { Task { await viewModel.search() } }
        .onChange(of: viewModel.query) { _, newValue in
            if newValue.count >= 2 {
                Task { await viewModel.search() }
            }
        }
        .navigationDestination(item: $selectedProfile) { profile in
            AppDetailView(app: profile)
        }
        .sheet(isPresented: $showPaywall) {
            PaywallView(reason: paywallReason)
        }
        .task { await store.refreshEntitlements() }
    }

    private var freeUsageBanner: some View {
        let remaining = UsageTracker.shared.remainingFreeAnalyses(isPremium: false)
        return Text("\(remaining) free analyses left today")
            .font(DS.captionFont)
            .foregroundStyle(.secondary)
            .listRowBackground(Color.clear)
    }

    private func addApp(_ result: AppSearchResult) async {
        guard UsageTracker.shared.canAnalyze(isPremium: store.isPremium) else {
            paywallReason = "You've used all \(FreemiumConfig.freeDailyAnalyses) free analyses for today."
            showPaywall = true
            return
        }

        do {
            let profile = try await viewModel.analyze(bundleId: result.bundleId)
            UsageTracker.shared.recordAnalysis(isPremium: store.isPremium)

            let watched = WatchedApp(
                bundleId: result.bundleId,
                appName: result.appName,
                developerName: result.developerName,
                iconUrl: result.iconUrl,
                lastKnownGrade: profile.riskScore?.overallGrade
            )
            modelContext.insert(watched)
            try modelContext.save()
            selectedProfile = profile
        } catch {
            viewModel.errorMessage = error.localizedDescription
        }
    }
}
