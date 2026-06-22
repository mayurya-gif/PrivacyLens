import SwiftUI
import SwiftData

struct SearchView: View {
    var onAnalyzeComplete: ((AppProfile) -> Void)? = nil

    @Environment(\.modelContext) private var modelContext
    @Environment(\.dismiss) private var dismiss
    @FocusState private var searchFocused: Bool
    @State private var viewModel = SearchViewModel()
    @State private var store = StoreKitManager.shared
    @State private var showPaywall = false
    @State private var paywallReason = ""

    var body: some View {
        VStack(spacing: 0) {
            searchBar
                .padding(.horizontal, DS.pagePadding)
                .padding(.vertical, 12)
                .background(Color(.systemGroupedBackground))

            if !viewModel.apiAvailable {
                apiOfflineBanner
            }

            if let analyzeError = viewModel.analyzeError {
                analyzeErrorBanner(analyzeError)
            }

            List {
                if !store.isPremium {
                    freeUsageBanner
                }

                if viewModel.isSearching {
                    HStack { Spacer(); ProgressView(); Spacer() }
                        .listRowBackground(Color.clear)
                } else if let error = viewModel.errorMessage {
                    ContentUnavailableView {
                        Label("Search unavailable", systemImage: "wifi.exclamationmark")
                    } description: {
                        Text(error)
                    }
                    .listRowBackground(Color.clear)
                } else if viewModel.query.count >= 2 && viewModel.results.isEmpty && !viewModel.isSearching {
                    ContentUnavailableView {
                        Label("No results", systemImage: "magnifyingglass")
                    } description: {
                        Text("Try a different app name.")
                    }
                    .listRowBackground(Color.clear)
                } else if viewModel.query.count < 2 {
                    ContentUnavailableView {
                        Label("Search the App Store", systemImage: "magnifyingglass")
                    } description: {
                        Text("Type at least 2 characters to find apps.")
                    }
                    .listRowBackground(Color.clear)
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
            .listStyle(.plain)
        }
        .navigationTitle("Search Apps")
        .navigationBarTitleDisplayMode(.inline)
        .sheet(isPresented: $showPaywall) {
            PaywallView(reason: paywallReason)
        }
        .task {
            await store.refreshEntitlements()
            await viewModel.refreshAPIStatus()
            searchFocused = true
        }
        .refreshable {
            await viewModel.refreshAPIStatus()
            if viewModel.apiAvailable, viewModel.query.count >= 2 {
                await viewModel.search()
            }
        }
        .onChange(of: viewModel.query) { _, newValue in
            viewModel.scheduleSearch(for: newValue)
        }
    }

    private var searchBar: some View {
        HStack(spacing: 10) {
            Image(systemName: "magnifyingglass")
                .foregroundStyle(.secondary)
            TextField("Search App Store apps", text: $viewModel.query)
                .textInputAutocapitalization(.never)
                .autocorrectionDisabled()
                .submitLabel(.search)
                .focused($searchFocused)
                .onSubmit { Task { await viewModel.search() } }
            if !viewModel.query.isEmpty {
                Button {
                    viewModel.query = ""
                    viewModel.results = []
                    viewModel.errorMessage = nil
                } label: {
                    Image(systemName: "xmark.circle.fill")
                        .foregroundStyle(.secondary)
                }
                .buttonStyle(.plain)
            }
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 10)
        .background(Color(.secondarySystemGroupedBackground))
        .clipShape(RoundedRectangle(cornerRadius: 12))
    }

    private var freeUsageBanner: some View {
        let remaining = UsageTracker.shared.remainingFreeAnalyses(isPremium: false)
        return Text("\(remaining) free analyses left today")
            .font(DS.captionFont)
            .foregroundStyle(.secondary)
            .listRowBackground(Color.clear)
    }

    private var apiOfflineBanner: some View {
        HStack(spacing: 8) {
            Image(systemName: "wifi.exclamationmark")
            Text("API offline — run `npm run dev:ios` in Terminal, then pull to refresh")
                .font(.caption)
        }
        .foregroundStyle(.white)
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal, 12)
        .padding(.vertical, 8)
        .background(Color.orange)
    }

    private func analyzeErrorBanner(_ message: String) -> some View {
        HStack(alignment: .top, spacing: 8) {
            Image(systemName: "exclamationmark.triangle.fill")
            Text(message)
                .font(.caption)
        }
        .foregroundStyle(.primary)
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal, 12)
        .padding(.vertical, 8)
        .background(Color(.secondarySystemGroupedBackground))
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
            if let onAnalyzeComplete {
                onAnalyzeComplete(profile)
            }
        } catch {
            // analyzeError is set in viewModel.analyze()
        }
    }
}
