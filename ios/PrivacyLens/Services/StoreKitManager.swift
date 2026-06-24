import Foundation
import StoreKit
import Observation

@Observable
@MainActor
final class StoreKitManager {
    static let shared = StoreKitManager()

    private(set) var isPremium = false
    private(set) var isFamilyPlan = false
    private(set) var products: [Product] = []
    private(set) var purchaseError: String?
    var isLoading = false

    #if DEBUG
    var debugPremiumEnabled: Bool {
        get { UserDefaults.standard.bool(forKey: "debugPremium") }
        set {
            UserDefaults.standard.set(newValue, forKey: "debugPremium")
            Task { await refreshEntitlements() }
        }
    }
    #endif

    private init() {}

    func loadProducts() async {
        do {
            products = try await Product.products(for: Array(FreemiumConfig.proProductIds))
        } catch {
            purchaseError = "Could not load subscription options."
        }
    }

    func refreshEntitlements() async {
        #if DEBUG
        if debugPremiumEnabled {
            isPremium = true
            isFamilyPlan = false
            return
        }
        #endif

        var hasEntitlement = false
        var family = false
        for await result in Transaction.currentEntitlements {
            guard case .verified(let transaction) = result else { continue }
            if FreemiumConfig.proProductIds.contains(transaction.productID), !transaction.isUpgraded {
                hasEntitlement = true
                if transaction.productID == PrivacyLensProduct.familyID {
                    family = true
                }
            }
        }
        isPremium = hasEntitlement
        isFamilyPlan = family
    }

    func purchasePro() async -> Bool {
        guard let product = products.first else {
            purchaseError = "Subscription unavailable. Try again later."
            return false
        }

        isLoading = true
        purchaseError = nil
        defer { isLoading = false }

        do {
            let result = try await product.purchase()
            switch result {
            case .success(let verification):
                guard case .verified(let transaction) = verification else {
                    purchaseError = "Purchase could not be verified."
                    return false
                }
                await transaction.finish()
                await refreshEntitlements()
                return isPremium
            case .userCancelled:
                return false
            case .pending:
                purchaseError = "Purchase is pending approval."
                return false
            @unknown default:
                return false
            }
        } catch {
            purchaseError = error.localizedDescription
            return false
        }
    }

    func restorePurchases() async {
        isLoading = true
        defer { isLoading = false }
        try? await AppStore.sync()
        await refreshEntitlements()
    }
}
