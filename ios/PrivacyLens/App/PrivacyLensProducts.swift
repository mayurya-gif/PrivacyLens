import StoreKit

enum PrivacyLensProduct {
    static let monthlyID = "com.privacylens.pro.monthly"
    static let annualID = "com.privacylens.pro.annual"
    static let familyID = "com.privacylens.pro.family"

    static var allIDs: Set<String> {
        [monthlyID, annualID, familyID]
    }
}
