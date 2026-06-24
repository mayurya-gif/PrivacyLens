import SwiftUI
import StoreKit

struct PaywallView: View {
    @Environment(\.dismiss) private var dismiss
    @State private var store = StoreKitManager.shared

    let reason: String

    var body: some View {
        NavigationStack {
            VStack(spacing: 24) {
                Image(systemName: "shield.lefthalf.filled")
                    .font(.system(size: 56))
                    .foregroundStyle(.tint)
                    .padding(.top, 32)

                VStack(spacing: 8) {
                    Text("PrivacyLens Pro")
                        .font(DS.heroFont)
                    Text(reason)
                        .font(DS.bodyFont)
                        .foregroundStyle(.secondary)
                        .multilineTextAlignment(.center)
                        .padding(.horizontal, 24)
                }

                VStack(alignment: .leading, spacing: 12) {
                    FeatureRow(icon: "magnifyingglass", text: "Unlimited app analyses")
                    FeatureRow(icon: "bell.badge", text: "Grade change alerts")
                    FeatureRow(icon: "chart.line.uptrend.xyaxis", text: "Full score history")
                    FeatureRow(icon: "infinity", text: "Unlimited watchlist apps")
                    FeatureRow(icon: "envelope.badge.shield.half.filled", text: "Dark web breach monitoring")
                    FeatureRow(icon: "person.crop.circle.badge.minus", text: "Data broker removal")
                    FeatureRow(icon: "doc.text.fill", text: "GDPR & CCPA rights letters")
                    FeatureRow(icon: "figure.2.and.child.holdinghands", text: "Family safety mode")
                }
                .padding(.horizontal, 32)

                if let product = store.products.first {
                    Button {
                        Task {
                            if await store.purchasePro() {
                                dismiss()
                            }
                        }
                    } label: {
                        if store.isLoading {
                            ProgressView()
                                .frame(maxWidth: .infinity)
                        } else {
                            Text("Subscribe — \(product.displayPrice)/month")
                                .frame(maxWidth: .infinity)
                        }
                    }
                    .buttonStyle(.borderedProminent)
                    .padding(.horizontal, DS.pagePadding)
                    .disabled(store.isLoading)
                } else {
                    ProgressView("Loading plans…")
                }

                Button("Restore purchases") {
                    Task { await store.restorePurchases() }
                }
                .font(DS.captionFont)

                #if DEBUG
                Toggle("Debug: Premium enabled", isOn: Binding(
                    get: { store.debugPremiumEnabled },
                    set: { store.debugPremiumEnabled = $0 }
                ))
                .font(DS.captionFont)
                .padding(.horizontal, DS.pagePadding)
                #endif

                if let error = store.purchaseError {
                    Text(error)
                        .font(DS.captionFont)
                        .foregroundStyle(.red)
                        .multilineTextAlignment(.center)
                        .padding(.horizontal)
                }

                Spacer()
            }
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Not now") { dismiss() }
                }
            }
            .task {
                await store.loadProducts()
                await store.refreshEntitlements()
            }
        }
    }
}

private struct FeatureRow: View {
    let icon: String
    let text: String

    var body: some View {
        Label(text, systemImage: icon)
            .font(DS.bodyFont)
    }
}
